
from pydantic import BaseModel

from backend.core.prompts import LAYOUT_TILING_PROMPT
from backend.core.templates import TEMPLATES, LayoutSlot
from backend.models.schemas import ReportSpec
from backend.services.geometry_service import GeometryTool
from backend.services.llm_service import llm_json


class VisualLayout(BaseModel):
    title: str
    x: int
    y: int
    width: int
    height: int


class LayoutTilingResponse(BaseModel):
    visuals: list[VisualLayout]


class LayoutTilingAgent:
    """
    Specialist in precise visual positioning and alignment.
    Supports Template-Driven selection (Gold Standard) with LLM fallback.
    """

    async def optimize_layout(self, spec: ReportSpec, template_key: str = "DHL_EXECUTIVE") -> ReportSpec:
        """
        Optimize the (x, y, width, height) coordinates for each page.
        1. Attempts to map visuals to the selected template slots.
        2. If template mapping succeeds, applies F-pattern validation.
        3. If template mapping fails (too many visuals), falls back to LLM optimization.
        """
        template = TEMPLATES.get(template_key, TEMPLATES["DHL_EXECUTIVE"])
        for page in spec.pages:
            if not page.visuals:
                continue

            # 1. Template-Driven Pass
            mapped_visuals = self._map_to_template(page.visuals, template)

            if mapped_visuals:
                # F-Pattern Validation — ensure a KPI is in the top-left quadrant
                if not GeometryTool.validate_f_pattern(mapped_visuals):
                    mapped_visuals = self._resolve_f_pattern_violation(mapped_visuals)
                page.visuals = mapped_visuals
                continue

            # 2. LLM Fallback Optimization (when visuals exceed template slots)
            user_prompt = (
                f"PAGE: {page.display_name}\n"
                f"CURRENT VISUALS:\n"
                + "\n".join(
                    [f"- {v.title}: {v.x},{v.y} {v.width}x{v.height}" for v in page.visuals]
                )
            )

            try:
                response = await llm_json(
                    prompt=user_prompt,
                    system=LAYOUT_TILING_PROMPT,
                    report_name=spec.report_name,
                    response_model=LayoutTilingResponse,
                )

                # Map optimized coordinates back to spec by matching title
                for opt in response.visuals:
                    for v in page.visuals:
                        if v.title == opt.title:
                            v.x = opt.x
                            v.y = opt.y
                            v.width = opt.width
                            v.height = opt.height

            except Exception:
                # Keep original coordinates if LLM optimization fails
                continue

        return spec

    def _resolve_f_pattern_violation(self, visuals: list) -> list:
        """Swaps a KPI into a top-left position if F-pattern is violated."""
        kpis = [v for v in visuals if v.visual_type in ["card", "kpi", "gauge"]]
        if not kpis:
            return visuals

        # Move the first KPI to (16, 16) to ensure top-left priority
        target_kpi = kpis[0]
        target_kpi.x, target_kpi.y = 16, 16
        return visuals

    def _map_to_template(self, visuals: list, template: any) -> list | None:
        """
        Greedily map visuals to the nearest valid slot in a template.
        Returns a list of visuals with new coordinates or None if mapping fails
        (e.g., more visuals than available slots).
        """
        import copy
        new_visuals = copy.deepcopy(visuals)
        available_slots = copy.deepcopy(template.slots)

        # Sort visuals: KPIs first so they take the Hero Row slots
        kpis = [v for v in new_visuals if v.visual_type in ["card", "kpi", "gauge"]]
        others = [v for v in new_visuals if v not in kpis]
        sorted_visuals = kpis + others

        for v in sorted_visuals:
            slot_found = False
            for i, slot in enumerate(available_slots):
                if v.visual_type in slot.types or "any" in slot.types:
                    v.x = slot.x
                    v.y = slot.y
                    v.width = slot.width
                    v.height = slot.height
                    available_slots.pop(i)
                    slot_found = True
                    break

            if not slot_found:
                # Too many visuals for this template — signal fallback to LLM
                return None

        return new_visuals
