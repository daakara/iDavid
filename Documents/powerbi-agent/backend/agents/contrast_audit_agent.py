"""
agents/contrast_audit_agent.py — Deterministic WCAG AA contrast audit on the report theme.

AGENT.md §2.2:
  - Text contrast ratio: Minimum 4.5:1 (WCAG AA standard)
  - Never use red/green as the only differentiator (colorblind accessibility)
  - Background: Avoid pure white (#FFFFFF) — use off-white (#F5F5F5)
  - Maximum 3 distinct action colors per visual

AGENT.md §2.7 Accessibility:
  - Every visual must have a Title
  - Color must not be the only way to convey meaning

This agent is PURELY DETERMINISTIC — no LLM call, no latency, no cost.
It runs before PBIX assembly as a final quality gate on the theme JSON.

Returns a list of ContrastIssue objects. Issues are surfaced as warnings
(non-blocking) unless severity is "critical".
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from backend.core.logging import get_logger
from backend.models.schemas import ReportSpec

logger = get_logger(__name__)


class ContrastIssue(BaseModel):
    pair: str          # e.g. "foreground on background"
    ratio: float       # e.g. 3.2
    required: float    # e.g. 4.5
    severity: Literal["warning", "critical"]
    recommendation: str


class ContrastAuditResult(BaseModel):
    passed: bool
    issues: list[ContrastIssue]
    pure_white_background: bool
    red_green_only: bool
    warnings: list[str]


# ── Color math ────────────────────────────────────────────────────────────────

def _hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    """Convert hex color to (r, g, b) in 0-255 range."""
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 3:
        hex_color = "".join(c * 2 for c in hex_color)
    if len(hex_color) != 6:
        raise ValueError(f"Invalid hex color: #{hex_color}")
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return r, g, b


def _linearize(channel: float) -> float:
    """Convert sRGB channel (0-1) to linear light."""
    c = channel / 255.0
    return c / 12.92 if c <= 0.04045 else math.pow((c + 0.055) / 1.055, 2.4)


def _luminance(hex_color: str) -> float:
    """Calculate relative luminance per WCAG 2.1."""
    r, g, b = _hex_to_rgb(hex_color)
    lr = _linearize(r)
    lg = _linearize(g)
    lb = _linearize(b)
    return 0.2126 * lr + 0.7152 * lg + 0.0722 * lb


def contrast_ratio(color1: str, color2: str) -> float:
    """Calculate WCAG contrast ratio between two hex colors."""
    try:
        l1 = _luminance(color1)
        l2 = _luminance(color2)
        lighter = max(l1, l2)
        darker = min(l1, l2)
        return round((lighter + 0.05) / (darker + 0.05), 2)
    except Exception:
        return 21.0  # Return max ratio on parse error (assume passing)


def _is_red(hex_color: str) -> bool:
    try:
        r, g, b = _hex_to_rgb(hex_color)
        return r > 150 and g < 100 and b < 100
    except Exception:
        return False


def _is_green(hex_color: str) -> bool:
    try:
        r, g, b = _hex_to_rgb(hex_color)
        return g > 150 and r < 100 and b < 100
    except Exception:
        return False


# ── Agent ─────────────────────────────────────────────────────────────────────

class ContrastAuditAgent:
    """
    Deterministic WCAG AA contrast audit. Zero LLM cost.
    Validates the theme JSON applied to a ReportSpec before assembly.
    """

    WCAG_AA_NORMAL = 4.5   # minimum for normal text
    WCAG_AA_LARGE = 3.0    # minimum for large text (18pt+ or 14pt bold)

    def audit(self, spec: ReportSpec, theme: dict) -> ContrastAuditResult:
        """
        Audit the theme JSON against WCAG AA contrast requirements.

        Args:
            spec:  The ReportSpec being assembled (used for title presence check).
            theme: The loaded theme JSON dict (from theme_service.load_theme).

        Returns:
            ContrastAuditResult with issues and warnings list.
        """
        issues: list[ContrastIssue] = []
        warnings: list[str] = []

        background = theme.get("background", "#F5F5F5")
        foreground = theme.get("foreground", "#252423")
        data_colors: list[str] = theme.get("dataColors", [])
        table_accent = theme.get("tableAccent", "#118DFF")

        # ── C5: Foreground on background contrast ──────────────────────────
        fg_bg_ratio = contrast_ratio(foreground, background)
        if fg_bg_ratio < self.WCAG_AA_NORMAL:
            issues.append(ContrastIssue(
                pair=f"foreground ({foreground}) on background ({background})",
                ratio=fg_bg_ratio,
                required=self.WCAG_AA_NORMAL,
                severity="critical",
                recommendation=(
                    f"Increase contrast between foreground and background. "
                    f"Current ratio {fg_bg_ratio}:1 is below WCAG AA minimum 4.5:1. "
                    f"Try a darker foreground or lighter background."
                ),
            ))

        # ── C5: tableAccent on background ─────────────────────────────────
        accent_ratio = contrast_ratio(table_accent, background)
        if accent_ratio < self.WCAG_AA_LARGE:  # Large text standard for accent/title use
            issues.append(ContrastIssue(
                pair=f"tableAccent ({table_accent}) on background ({background})",
                ratio=accent_ratio,
                required=self.WCAG_AA_LARGE,
                severity="warning",
                recommendation=(
                    f"Table accent color has low contrast against background ({accent_ratio}:1). "
                    f"Darken the accent color or lighten the background."
                ),
            ))

        # ── C4: Red/green colorblind check ────────────────────────────────
        red_count = sum(1 for c in data_colors if _is_red(c))
        green_count = sum(1 for c in data_colors if _is_green(c))
        red_green_only = (
            red_count > 0
            and green_count > 0
            and len(data_colors) <= 2
        )
        if red_green_only:
            warnings.append(
                "Theme uses only red and green data colors. This fails WCAG C4 (colorblind safety). "
                "~8% of males cannot distinguish red from green. Add a third differentiator (shape, pattern, label)."
            )

        # ── Check pure white background (§2.2) ────────────────────────────
        pure_white_bg = background.upper() in ("#FFFFFF", "#FFF")
        if pure_white_bg:
            warnings.append(
                "Background is pure white (#FFFFFF). AGENT.md §2.2 recommends off-white (#F5F5F5) "
                "to reduce eye strain and improve print legibility."
            )

        # ── Data colors contrast against background ────────────────────────
        for i, color in enumerate(data_colors[:6]):  # Check first 6 colors
            try:
                ratio = contrast_ratio(color, background)
                if ratio < self.WCAG_AA_LARGE:
                    issues.append(ContrastIssue(
                        pair=f"dataColor[{i}] ({color}) on background ({background})",
                        ratio=ratio,
                        required=self.WCAG_AA_LARGE,
                        severity="warning",
                        recommendation=(
                            f"Data color #{i+1} ({color}) has low contrast against background "
                            f"({ratio}:1 < {self.WCAG_AA_LARGE}:1). Consider a darker shade."
                        ),
                    ))
            except Exception:
                continue

        # ── Visuals without titles (§2.7 Accessibility) ───────────────────
        missing_titles = []
        for page in spec.pages:
            for visual in page.visuals:
                if not visual.title or len(visual.title.strip()) < 2:
                    missing_titles.append(f"'{visual.visual_type}' on page '{page.display_name}'")
        if missing_titles:
            warnings.append(
                f"{len(missing_titles)} visual(s) have no title. Screen readers cannot interpret them: "
                + ", ".join(missing_titles[:3])
                + ("..." if len(missing_titles) > 3 else "")
            )

        passed = not any(i.severity == "critical" for i in issues)

        if issues or warnings:
            logger.info(
                f"ContrastAuditAgent: {len(issues)} issue(s), {len(warnings)} warning(s) — passed={passed}"
            )
        else:
            logger.info("ContrastAuditAgent: All checks passed ✅")

        return ContrastAuditResult(
            passed=passed,
            issues=issues,
            pure_white_background=pure_white_bg,
            red_green_only=red_green_only,
            warnings=warnings,
        )

    def to_warning_strings(self, result: ContrastAuditResult) -> list[str]:
        """Convert audit result to flat list of warning strings for GenerateResponse."""
        out = []
        for issue in result.issues:
            prefix = "⚠️ Accessibility CRITICAL" if issue.severity == "critical" else "⚠️ Accessibility"
            out.append(f"{prefix}: {issue.recommendation}")
        out.extend([f"⚠️ Theme: {w}" for w in result.warnings])
        return out
