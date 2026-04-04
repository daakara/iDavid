"""
agents/template_selection_agent.py — Selects the optimal layout template for a report.

Closes the gap documented in AGENT.md §6.1: "Skeleton Pass selects a Gold Standard
layout template based on intent." Previously the system always defaulted to DHL_EXECUTIVE
regardless of what the user asked for.

Approach:
  1. Fast keyword classifier (deterministic, zero LLM cost) — handles obvious signals.
  2. LLM fallback for ambiguous prompts.

Returns a template key from TEMPLATES registry in core/templates.py.
"""

from __future__ import annotations

from pydantic import BaseModel

from backend.core.config import settings
from backend.core.logging import get_logger
from backend.core.templates import TEMPLATES
from backend.services.llm_service import llm_json

logger = get_logger(__name__)


class TemplateSelection(BaseModel):
    template_key: str
    reasoning: str
    audience: str  # "executive" | "analyst" | "mobile"


# ── Keyword signals ────────────────────────────────────────────────────────────

_EXECUTIVE_SIGNALS = {
    "executive", "ceo", "cfo", "coo", "board", "overview", "summary",
    "kpi", "scorecard", "dashboard", "performance", "headline", "c-suite",
    "leadership", "management", "strategic", "high-level", "top-line",
}

_ANALYST_SIGNALS = {
    "analyst", "analysis", "deep dive", "deep-dive", "drill", "detail",
    "breakdown", "matrix", "cross-tab", "exploration", "investigate",
    "granular", "segment", "cohort", "trend", "variance", "root cause",
    "data science", "statistical", "distribution", "scatter",
}

_MOBILE_SIGNALS = {
    "mobile", "phone", "tablet", "ipad", "android", "ios", "app",
    "on-the-go", "field", "responsive",
}

_SYSTEM_PROMPT = """
You are a Power BI Report Architect. Given a report description, classify its intent
and select the most appropriate layout template.

Available templates:
- DHL_EXECUTIVE: Hero KPI row + Insight Bar + 2-column charts. Best for C-suite dashboards,
  KPI overviews, executive summaries, and performance dashboards.
- DEEP_DIVE_ANALYST: Left slicer rail + wide matrix + detail charts. Best for analyst
  deep-dives, data exploration, drill-through pages, and cross-tabulation.
- MOBILE_OPTIMIZED: Single-column stacked layout (360px wide). Best for mobile/tablet
  consumption, field teams, and any request mentioning mobile or phone.

Return ONLY a JSON object:
{
  "template_key": "DHL_EXECUTIVE" | "DEEP_DIVE_ANALYST" | "MOBILE_OPTIMIZED",
  "reasoning": "one sentence explaining why",
  "audience": "executive" | "analyst" | "mobile"
}
"""


class TemplateSelectionAgent:
    """
    Selects the correct layout template from the user prompt.
    Uses deterministic keyword matching first; falls back to LLM for ambiguous cases.
    """

    def select(self, prompt: str) -> TemplateSelection:
        """
        Synchronous keyword-based selection. Used as a fast path.
        Returns a TemplateSelection without an LLM call.
        """
        lower = prompt.lower()
        tokens = set(lower.split())

        mobile_hits = sum(1 for sig in _MOBILE_SIGNALS if sig in lower)
        analyst_hits = sum(1 for sig in _ANALYST_SIGNALS if sig in lower)
        exec_hits = sum(1 for sig in _EXECUTIVE_SIGNALS if sig in tokens)

        if mobile_hits > 0:
            return TemplateSelection(
                template_key="MOBILE_OPTIMIZED",
                reasoning="Mobile/tablet keywords detected in prompt.",
                audience="mobile",
            )
        if analyst_hits > exec_hits:
            return TemplateSelection(
                template_key="DEEP_DIVE_ANALYST",
                reasoning="Analyst/deep-dive keywords outweigh executive signals.",
                audience="analyst",
            )

        # Default to executive — it's the most broadly applicable
        return TemplateSelection(
            template_key="DHL_EXECUTIVE",
            reasoning="Executive/dashboard signals detected or no strong signal found.",
            audience="executive",
        )

    async def select_async(self, prompt: str) -> TemplateSelection:
        """
        Async version that uses LLM for ambiguous cases where keyword scores are tied.
        Falls back to deterministic selection on any error.
        """
        lower = prompt.lower()
        mobile_hits = sum(1 for sig in _MOBILE_SIGNALS if sig in lower)
        analyst_hits = sum(1 for sig in _ANALYST_SIGNALS if sig in lower)
        exec_hits = sum(1 for sig in _EXECUTIVE_SIGNALS if sig in lower.split())

        max_score = max(mobile_hits, analyst_hits, exec_hits)
        scores = [mobile_hits, analyst_hits, exec_hits]
        is_ambiguous = scores.count(max_score) > 1 or max_score == 0

        if not is_ambiguous or settings.gen_fast_mode:
            return self.select(prompt)

        # Ambiguous — use LLM to resolve
        logger.info("TemplateSelectionAgent: Ambiguous prompt — using LLM classifier")
        try:
            result = await llm_json(
                prompt=f"REPORT DESCRIPTION:\n{prompt[:500]}",
                system=_SYSTEM_PROMPT,
                report_name="template_selection",
                response_model=TemplateSelection,
            )
            # Validate returned key is in registry
            if result.template_key not in TEMPLATES:
                logger.warning(
                    f"LLM returned unknown template key '{result.template_key}', defaulting to DHL_EXECUTIVE"
                )
                result.template_key = "DHL_EXECUTIVE"
            logger.info(
                f"TemplateSelectionAgent: Selected '{result.template_key}' — {result.reasoning}"
            )
            return result
        except Exception as e:
            logger.warning(f"TemplateSelectionAgent: LLM fallback failed ({e}), using keyword result")
            return self.select(prompt)
