"""
agents/title_engineer_agent.py — Rewrites visual titles into Evergreen T1-compliant takeaway sentences.

AGENT.md §3.1 T1: "8–12 word descriptive title is a full sentence, left-justified, upper left.
Use a full takeaway sentence, not a generic phrase."

This is the single biggest lever for improving Evergreen scores. The LLM generation
prompt requests good titles but they are routinely ignored or shortened (e.g. "Monthly Revenue"
instead of "Monthly Revenue Rose 12% Consistently Over the Past Six Months").

Architecture:
  - Batches ALL visuals across ALL pages in one LLM call (efficient).
  - Skips visuals already meeting the 8–12 word standard.
  - Skips slicer and multiRowCard visuals (not data-story titles).
  - Falls back to original title on any error.
"""

from __future__ import annotations

from pydantic import BaseModel

from backend.core.logging import get_logger
from backend.models.schemas import ReportSpec, VisualSpec
from backend.services.llm_service import llm_json

logger = get_logger(__name__)

# Visual types that don't need takeaway titles (they are controls, not findings)
_SKIP_TYPES = {"slicer", "multiRowCard", "tableEx", "matrix"}

_SYSTEM_PROMPT = """
You are a Data Storytelling Specialist. Your job is to rewrite Power BI visual titles
into compelling takeaway sentences following the Evergreen T1 standard:

Rules:
- Every title MUST be a full sentence that states the KEY FINDING or INSIGHT, not just a label.
- Length: exactly 8–12 words (count carefully).
- Tense: present or past tense stating what the data shows.
- No jargon: write for a business audience.
- Good example: "Monthly Revenue Rose 12% Driven by UK Electronics Growth"
- Bad example: "Monthly Revenue" (too short, no insight)
- Bad example: "The monthly revenue trend for the current fiscal year shows consistent upward growth across all regions" (too long)

Return ONLY a JSON object with the rewritten titles:
{
  "titles": [
    { "original": "...", "rewritten": "..." },
    ...
  ]
}
"""


class TitleRewrite(BaseModel):
    original: str
    rewritten: str


class TitleEngineerResponse(BaseModel):
    titles: list[TitleRewrite]


class TitleEngineerAgent:
    """
    Post-generation agent that rewrites every generic visual title into
    an Evergreen T1-compliant 8-12 word takeaway sentence.
    Runs after layout tiling, before narrative population.
    """

    async def rewrite_titles(self, spec: ReportSpec, context: str = "") -> ReportSpec:
        """
        Rewrites titles across all pages in one batched LLM call.
        Skips visuals already meeting the 8-12 word rule.
        Returns the mutated spec (same object).
        """
        # Collect visuals that need rewriting
        candidates: list[tuple[str, VisualSpec]] = []

        for page in spec.pages:
            for visual in page.visuals:
                if visual.visual_type in _SKIP_TYPES:
                    continue
                if not visual.title:
                    continue
                word_count = len(visual.title.split())
                if 8 <= word_count <= 12:
                    continue  # Already T1-compliant, skip
                candidates.append((page.display_name, visual))

        if not candidates:
            logger.info("TitleEngineerAgent: All titles already T1-compliant, skipping")
            return spec

        logger.info(f"TitleEngineerAgent: Rewriting {len(candidates)} titles")

        # Build batch prompt
        title_list = "\n".join(
            f'{i+1}. [{page}] [{v.visual_type}] "{v.title}" (fields: {v.fields[:3]})'
            for i, (page, v) in enumerate(candidates)
        )
        user_prompt = (
            f"REPORT CONTEXT: {context or spec.report_name}\n\n"
            f"VISUAL TITLES TO REWRITE:\n{title_list}\n\n"
            "Rewrite each title as an 8-12 word takeaway sentence. "
            "Use the visual type and field names as hints for what the data shows."
        )

        try:
            response = await llm_json(
                prompt=user_prompt,
                system=_SYSTEM_PROMPT,
                report_name=spec.report_name,
                response_model=TitleEngineerResponse,
            )

            # Build lookup: original → rewritten
            rewrite_map: dict[str, str] = {
                r.original: r.rewritten
                for r in response.titles
                if r.rewritten and 6 <= len(r.rewritten.split()) <= 16
            }

            # Apply rewrites
            applied = 0
            for _, visual in candidates:
                new_title = rewrite_map.get(visual.title)
                if new_title:
                    visual.title = new_title[:200]  # respect schema max_length
                    applied += 1

            logger.info(f"TitleEngineerAgent: Applied {applied}/{len(candidates)} rewrites")

        except Exception as e:
            logger.warning(f"TitleEngineerAgent: Batch rewrite failed ({e}), keeping original titles")

        return spec
