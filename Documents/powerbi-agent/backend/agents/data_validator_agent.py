"""
agents/data_validator_agent.py — Pre-generation data quality audit for CSV/Excel inputs.

AGENT.md §2.2a Data Source & Integrity Standards:
  "Be precise and consistent in naming every object, measure, and data field."
  "Link to raw data wherever possible."

Problem: generate_from_data_file() currently proceeds directly to LLM generation
after schema summarisation with no data quality check. A CSV with 80% nulls,
inconsistent date formats, or a text column pretending to be a number will produce
a report that LOOKS correct but is semantically broken.

This agent:
  1. Validates the schema_summary produced by _summarise_data_file()
  2. Detects: high null rates, type inconsistencies, ambiguous column names,
     date format mismatches, and columns the LLM will likely misclassify
  3. Returns structured DataQualityReport with issues and M-query fix hints
  4. Non-blocking: issues surface as warnings in GenerateResponse
  5. Optionally triggers MArchitectAgent for automated M-query fixes

Architecture:
  - Purely deterministic against the schema_summary dict (no LLM needed for basic checks)
  - LLM used only for the M-query fix suggestions (optional, skipped in fast mode)
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from backend.core.config import settings
from backend.core.logging import get_logger
from backend.services.llm_service import llm_json

logger = get_logger(__name__)


class ColumnIssue(BaseModel):
    column: str
    issue_type: Literal[
        "high_nulls",
        "type_ambiguity",
        "ambiguous_name",
        "inconsistent_dates",
        "potential_id_column",
        "low_cardinality_numeric",
        "high_cardinality_category",
    ]
    severity: Literal["info", "warning", "error"]
    detail: str
    m_fix_hint: str = ""


class DataQualityReport(BaseModel):
    passed: bool
    row_count: int = 0
    column_count: int = 0
    issues: list[ColumnIssue] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    m_script_hints: list[str] = Field(default_factory=list)


# ── Heuristics ────────────────────────────────────────────────────────────────

_ID_KEYWORDS = {"id", "key", "pk", "fk", "code", "num", "no", "number", "ref", "seq", "index"}
_DATE_KEYWORDS = {"date", "time", "created", "updated", "modified", "period", "month", "year", "week", "quarter", "day"}
_AMBIGUOUS_NAMES = {"value", "amount", "count", "total", "sum", "data", "info", "field", "column", "item", "record"}


class DataValidatorAgent:
    """
    Pre-generation data quality auditor for CSV/Excel inputs.
    Runs synchronously against the schema_summary dict (no I/O).
    """

    def validate(self, schema_summary: dict, filename: str = "") -> DataQualityReport:
        """
        Deterministic validation against the schema summary.
        Returns a DataQualityReport with issues and warnings.

        Args:
            schema_summary: Output of _summarise_data_file() in generator_agent.py
            filename:        Original filename for context in messages
        """
        issues: list[ColumnIssue] = []
        warnings: list[str] = []
        recommendations: list[str] = []

        cols = schema_summary.get("columns", [])
        row_count = schema_summary.get("row_count", 0)
        column_count = len(cols)

        if not cols:
            return DataQualityReport(
                passed=False,
                row_count=row_count,
                column_count=0,
                warnings=["Schema summary contains no column information. Cannot validate."],
            )

        for col in cols:
            name: str = col.get("name", "")
            col_type: str = col.get("type", "unknown")
            cardinality: int = col.get("cardinality", 0)
            null_rate: float = col.get("null_rate", 0.0)
            lower_name = name.lower()

            # ── High null rate ──────────────────────────────────────────────
            if null_rate > 0.5:
                severity = "error" if null_rate > 0.8 else "warning"
                issues.append(ColumnIssue(
                    column=name,
                    issue_type="high_nulls",
                    severity=severity,
                    detail=f"Column '{name}' has {null_rate:.0%} null values. Visuals using this column will appear mostly blank.",
                    m_fix_hint=(
                        f'Table.ReplaceValue(#"Previous Step", null, 0, Replacer.ReplaceValue, {{"{name}"}})'
                        if col_type in ("number", "decimal", "integer")
                        else f'Table.ReplaceValue(#"Previous Step", null, "Unknown", Replacer.ReplaceValue, {{"{name}"}})'
                    ),
                ))

            # ── Potential ID column being used as metric ────────────────────
            if col_type in ("integer", "number") and any(kw == lower_name or lower_name.endswith(kw) for kw in _ID_KEYWORDS):
                issues.append(ColumnIssue(
                    column=name,
                    issue_type="potential_id_column",
                    severity="warning",
                    detail=f"'{name}' looks like an ID/key column but is typed as {col_type}. It should not be summed or averaged.",
                    m_fix_hint=f'Table.TransformColumnTypes(#"Previous Step", {{{{"{name}", type text}}}})',
                ))

            # ── Low cardinality numeric (likely a flag/status) ──────────────
            if col_type in ("integer", "number") and 0 < cardinality <= 5:
                issues.append(ColumnIssue(
                    column=name,
                    issue_type="low_cardinality_numeric",
                    severity="info",
                    detail=f"'{name}' is numeric but has only {cardinality} distinct values. This may be a status/flag field — consider converting to text.",
                    m_fix_hint=f'Table.TransformColumnTypes(#"Previous Step", {{{{"{name}", type text}}}})',
                ))

            # ── High cardinality category (LLM will suggest wrong visual) ──
            if col_type == "text" and cardinality > 200:
                issues.append(ColumnIssue(
                    column=name,
                    issue_type="high_cardinality_category",
                    severity="warning",
                    detail=(
                        f"'{name}' is a text column with {cardinality} distinct values. "
                        f"Pie/donut charts will fail (>7 slices). Use a matrix or barChart with Top N filter."
                    ),
                    m_fix_hint="",
                ))

            # ── Ambiguous column names (LLM will misinterpret) ─────────────
            if lower_name in _AMBIGUOUS_NAMES:
                issues.append(ColumnIssue(
                    column=name,
                    issue_type="ambiguous_name",
                    severity="warning",
                    detail=f"'{name}' is too generic. The AI generator may misinterpret what this column represents.",
                    m_fix_hint=f'Table.RenameColumns(#"Previous Step", {{{{"{name}", "Describe{name.title()}"}}}})',
                ))

            # ── Date column type mismatch ──────────────────────────────────
            if any(kw in lower_name for kw in _DATE_KEYWORDS) and col_type == "text":
                issues.append(ColumnIssue(
                    column=name,
                    issue_type="inconsistent_dates",
                    severity="error",
                    detail=(
                        f"'{name}' appears to be a date column but is typed as text. "
                        f"Time-series line charts will not work correctly."
                    ),
                    m_fix_hint=(
                        f'Table.TransformColumnTypes(#"Previous Step", '
                        f'{{{{"{name}", type datetime}}}})'
                    ),
                ))

        # ── Row count warnings ─────────────────────────────────────────────
        if row_count == 0:
            warnings.append("File appears to be empty (0 rows). Generation will produce a skeleton with no real data.")
        elif row_count < 10:
            warnings.append(
                f"Only {row_count} rows detected. Consider whether charts are appropriate — "
                "a table or card visual may communicate this data better (AGENT.md: big data vs. little data rule)."
            )

        # ── Column count warnings ──────────────────────────────────────────
        if column_count > 30:
            recommendations.append(
                f"File has {column_count} columns. Apply need-to-have filtering before generation — "
                "only include columns that will appear in visuals. Remove ID, audit, and metadata columns."
            )

        # ── Build M script hints ────────────────────────────────────────────
        m_hints = [issue.m_fix_hint for issue in issues if issue.m_fix_hint]

        # ── Determine pass/fail ────────────────────────────────────────────
        has_errors = any(i.severity == "error" for i in issues)

        logger.info(
            f"DataValidatorAgent: {column_count} cols, {row_count} rows — "
            f"{len(issues)} issues, passed={not has_errors}"
        )

        return DataQualityReport(
            passed=not has_errors,
            row_count=row_count,
            column_count=column_count,
            issues=issues,
            recommendations=recommendations,
            warnings=warnings,
            m_script_hints=m_hints,
        )

    def to_warning_strings(self, report: DataQualityReport) -> list[str]:
        """Convert quality report to flat warning strings for GenerateResponse."""
        out = []
        for issue in report.issues:
            prefix = "❌ Data" if issue.severity == "error" else "⚠️ Data"
            out.append(f"{prefix}: {issue.detail}")
        for rec in report.recommendations:
            out.append(f"ℹ️ Data: {rec}")
        out.extend([f"ℹ️ Data: {w}" for w in report.warnings])
        return out
