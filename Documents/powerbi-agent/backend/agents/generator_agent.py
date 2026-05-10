"""
agents/generator_agent.py — Converts input into a Power BI ReportSpec and assembles a PBIX.

Architecture:
  - generate_from_*() methods: call LLM, return GenerateResponse
  - All user-supplied strings pass through validation before use
  - Output paths built via safe_output_path() to prevent path traversal

Phase 9 Pipeline (generate_from_text):
  1. IntentClassifierAgent  → structured GenerationBrief (domain, audience, KPIs, template)
  2. LLM draft              → full ReportSpec using enriched prompt
  3. _refine_if_needed      → specialist critique + optional refinement pass
  4. _run_phase7_and_build  → layout tiling (template-aware) → title rewrite →
                              DAX → narrative → docs → contrast audit → PBIX assembly
"""

import asyncio
import time
from pathlib import Path

from backend.agents.contrast_audit_agent import ContrastAuditAgent
from backend.agents.dax_generator_agent import DAXGeneratorAgent
from backend.agents.data_validator_agent import DataValidatorAgent
from backend.agents.documentation_agent import DataDictionaryAgent
from backend.agents.intent_classifier_agent import IntentClassifierAgent
from backend.agents.layout_tiling_agent import LayoutTilingAgent
from backend.agents.m_architect_agent import MArchitectAgent
from backend.agents.narrative_specialist import NarrativeSpecialistAgent
from backend.agents.orchestrator_agent import OrchestratorAgent
from backend.agents.quality_gate_worker import QualityGateWorker
from backend.agents.template_selection_agent import TemplateSelectionAgent
from backend.agents.theme_architect_agent import BrandDNA, ThemeArchitectAgent
from backend.agents.title_engineer_agent import TitleEngineerAgent
from backend.core.config import settings
from backend.core.logging import get_logger
from backend.core.prompts import GENERATOR_SYSTEM_PROMPT, MODIFIER_SYSTEM_PROMPT
from backend.core.validation import safe_output_path
from backend.models.schemas import GenerateResponse, ReportSpec
from backend.services.geometry_service import GeometryTool
from backend.services.llm_service import llm_json
from backend.services.pbix_service import assemble_pbix, parse_report_spec, validate_report_spec
from backend.services.theme_service import load_theme

from backend.agents.supervisor import Supervisor
from backend.models.agent_context import AgentRunContext, WorkerInput

logger = get_logger(__name__)


def suggest_visuals_from_schema(schema_summary: dict) -> str:
    """
    Analyse a data schema and return structured visual recommendations for the generator prompt.
    Covers: time-series → lineChart, comparison → barChart, KPI cards, geographic → filledMap,
    part-to-whole (≤7 categories) → donutChart, distribution → columnChart histogram,
    correlation → scatterChart, variance → waterfallChart, interaction → slicer.
    """
    hints = []
    cols = schema_summary.get("columns", [])
    prompt_context = schema_summary.get("summary", "").lower()

    # Column classification
    time_cols = [
        c["name"] for c in cols
        if c.get("type") == "datetime"
        or any(k in c["name"].lower() for k in ["date", "month", "year", "period", "week", "quarter"])
    ]
    geo_cols = [
        c["name"] for c in cols
        if any(k in c["name"].lower() for k in ["country", "region", "state", "city", "zip", "postal", "location", "latitude", "longitude"])
    ]
    cat_cols = [
        c["name"] for c in cols
        if c.get("type") == "text" and c.get("cardinality", 999) <= 50
    ]
    metric_cols = [
        c["name"] for c in cols
        if c.get("type") in ["number", "decimal", "integer", "float"]
        and not any(k in c["name"].lower() for k in ["id", "zip", "code", "postal", "phone"])
    ]
    variance_cols = [
        c["name"] for c in metric_cols
        if any(k in c.lower() for k in ["variance", "diff", "change", "delta", "vs"])
    ]

    # Time-series → lineChart (highest priority for trend data)
    if time_cols and metric_cols:
        hints.append(
            f"MUST include a lineChart for '{metric_cols[0]}' over '{time_cols[0]}' "
            f"(time series data — this is the primary trend visual)."
        )

    # KPI cards for headline metrics
    if metric_cols:
        kpi_targets = metric_cols[:5]
        hints.append(
            f"MUST include card visuals (Hero Row) for each key metric: {', '.join(kpi_targets)}."
        )

    # Variance → waterfallChart
    if variance_cols:
        hints.append(
            f"Use a waterfallChart to show the components of '{variance_cols[0]}' "
            f"(appropriate for showing variance or change breakdown)."
        )

    # Category comparison → barChart or treemap
    if cat_cols and metric_cols:
        hints.append(
            f"Use a barChart (sorted descending) to compare '{metric_cols[0]}' across '{cat_cols[0]}' categories."
        )

    # Geographic distribution → filledMap
    if geo_cols and metric_cols:
        hints.append(
            f"Use a filledMap to show geographic distribution of '{metric_cols[0]}' by '{geo_cols[0]}'."
        )

    # Filtering → slicer (Essential for interactivity)
    if cat_cols:
        slicer_targets = cat_cols[:3]
        hints.append(
            f"Add slicer visuals for {', '.join(slicer_targets)} to allow report filtering."
        )
    if time_cols:
        hints.append(f"Add a slicer for '{time_cols[0]}' (date range) to control report time scope.")

    # High-cardinality categories → matrix or treemap
    high_card_cat_cols = [c["name"] for c in cols if c.get("type") == "text" and c.get("cardinality", 0) > 50]
    if high_card_cat_cols and metric_cols:
        hints.append(
            f"Use a matrix or treemap (NOT a pie chart) for '{high_card_cat_cols[0]}' "
            f"to handle the high number of distinct values."
        )

    if not hints:
        return "Choose appropriate visuals for the data types provided. Include KPI cards in the Hero Row."

    return (
        "VISUAL SELECTION GUIDANCE (based on data schema analysis — follow these rules):\n"
        + "\n".join(f"- {h}" for h in hints)
    )


class GeneratorAgent:
    """
    Stateless agent. One instance per application, injected via dependency.
    All methods are async and safe to call concurrently.
    """

    def __init__(self, output_dir: Path | None = None) -> None:
        self.output_dir = output_dir or settings.output_dir
        self.supervisor = Supervisor()
        self.quality_gate = QualityGateWorker()
        self.orchestrator = OrchestratorAgent()

        # Phase 7 V2 Agents
        self.layout_tiler = LayoutTilingAgent()
        self.dax_generator = DAXGeneratorAgent()
        self.m_architect = MArchitectAgent()
        self.doc_agent = DataDictionaryAgent()
        self.theme_architect = ThemeArchitectAgent()
        self.narrative_specialist = NarrativeSpecialistAgent()

        # Phase 9 New Agents
        self.intent_classifier = IntentClassifierAgent()
        self.template_selector = TemplateSelectionAgent()
        self.title_engineer = TitleEngineerAgent()
        self.contrast_auditor = ContrastAuditAgent()
        self.data_validator = DataValidatorAgent()

    # ── Public interface ──────────────────────────────────────────────────────

    async def generate_from_text(
        self, prompt: str, page_count: int = 1
    ) -> GenerateResponse:
        """
        Main flow for text-to-PBIX.
        Pipeline: IntentClassify → Draft → Review/Refine → Phase7+Build
        """
        context = self.supervisor.start_run(metadata={"prompt": prompt, "page_count": page_count})
        try:
            logger.info("Generator: Classifying prompt intent", extra={"page_count": page_count})

            # 1. Intent Classification Pass
            from backend.agents.intent_classifier_agent import IntentClassifierInput
            brief_output = await self.intent_classifier.run(WorkerInput(
                context=context,
                params=IntentClassifierInput(prompt=prompt, page_count=page_count)
            ))

            if brief_output.error:
                raise Exception(f"Intent classification failed: {brief_output.error}")

            brief = brief_output.result
            logger.info(
                f"Generator: Brief — domain={brief.domain}, audience={brief.audience}, "
                f"template={brief.template_key}, kpis={brief.required_kpis}"
            )

            # 2. Draft Pass — use the enriched prompt from the brief
            generation_prompt = (
                f"Create a {page_count}-page Power BI report.\n\n"
                f"{brief.enriched_prompt}"
            )
            spec_dict = await llm_json(
                prompt=generation_prompt,
                system=GENERATOR_SYSTEM_PROMPT,
                report_name=prompt[:50],
            )
            spec = parse_report_spec(spec_dict, source_prompt=prompt)
            context.add_artifact(producer="DraftGenerator", data=spec)

            # 3. Review + Refine Pass
            spec = await self._refine_if_needed(spec, prompt)

            # 4. Phase 7 Optimization & Assembly (template_key from brief)
            return await self._run_phase7_and_build(
                spec, context_str=prompt, run_context=context, template_key=brief.template_key
            )

            self.supervisor.complete_run(context.run_id)
            return response
        except Exception as e:
            self.supervisor.fail_run(context.run_id, str(e))
            raise e

    def _persist_documentation(self, spec: ReportSpec, doc: any) -> None:
        """Saves the generated data dictionary to the output directory."""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        doc_filename = f"{spec.report_name}_docs_{timestamp}.json"
        doc_path = safe_output_path(self.output_dir, doc_filename, ".json")
        try:
            with open(doc_path, "w") as f:
                f.write(doc.model_dump_json(indent=2))
        except Exception as e:
            logger.warning(f"Failed to persist documentation: {e}")

    async def _plan_report_narrative(self, prompt: str, page_count: int) -> str:
        """Recommendation #1: Propose a multi-page journey before generation."""
        system_prompt = (
            "You are a Report Experience Designer. Your goal is to propose a logical "
            "narrative journey for a Power BI report. Each page should have a clear "
            "focus (e.g. Overview -> Trends -> Deep-Dive)."
        )
        user_prompt = f"Propose a {page_count}-page journey for: {prompt}"

        try:
            # We use a simple text response here to keep it flexible
            from backend.services.llm_service import gemini_complete
            plan = await gemini_complete(f"{system_prompt}\n\n{user_prompt}")
            return plan
        except Exception:
            return f"{page_count}-page summary report"

    async def _populate_narrative(self, spec: ReportSpec, prompt: str, measures: list) -> None:
        """Recommendation #4: Populates the Insight Bar with a real finding."""
        if not spec.pages:
            return

        summary = await self.narrative_specialist.generate_executive_summary(prompt, measures)

        # Look for the Insight Bar slot (usually named INSIGHT_BAR or y around 152)
        for visual in spec.pages[0].visuals:
            if "INSIGHT" in (visual.title or "").upper() or visual.y == 152:
                visual.title = f"Finding: {summary}"
                logger.info(f"Generator: Populated Narrative Insight: {summary}")
                break

    async def _refine_if_needed(self, spec: ReportSpec, original_context: str) -> ReportSpec:
        """Helper to run the Specialist Critique and Refinement pass."""
        from backend.services.pbix_parser import DataModelInfo, PageInfo, PbixReport, VisualInfo

        # Skip if fast mode
        if settings.gen_fast_mode:
            return spec

        # Convert Spec to Info for analysis
        mock_pages = []
        for p in spec.pages:
            mock_visuals = []
            for v in p.visuals:
                mock_visuals.append(VisualInfo(
                    name=v.visual_type, visual_type=v.visual_type, title=v.title,
                    x=v.x, y=v.y, width=v.width, height=v.height,
                    has_title=bool(v.title), page_name=p.name, fields=v.fields
                ))
            mock_pages.append(PageInfo(
                name=p.name, display_name=p.display_name,
                width=p.width, height=p.height,
                visual_count=len(p.visuals), visuals=mock_visuals
            ))

        mock_report = PbixReport(
            path="mock",
            report_name=spec.report_name,
            pages=mock_pages,
            data_model=DataModelInfo(tables=[], relationships=[], measures=[])
        )

        logger.info(f"Generator: Reviewing spec for {original_context}")

        # Start a sub-run or use existing context if available
        # For now, we'll create a new context as _refine_if_needed doesn't have it passed in.
        # Ideally, we should pass context down.
        context = self.supervisor.start_run(metadata={"refine_context": original_context})

        from backend.agents.critique_worker import CritiqueWorker
        critique_worker = CritiqueWorker()
        critique_output = await critique_worker.run(WorkerInput(context=context, params=mock_report))

        if critique_output.error:
            logger.warning(f"Generator: Critique failed during refinement: {critique_output.error}")
            return spec

        critique = critique_output.result

        if critique.overall_score < 4.0:
            logger.info(f"Generator: Refining spec (Score: {critique.overall_score}) for {original_context}")
            refine_prompt = (
                f"CONTEXT: {original_context}\n\n"
                f"CURRENT SPEC: {spec.model_dump_json()}\n\n"
                f"SPECIALIST FEEDBACK:\n"
                f"Critical Issues: {critique.critical_issues}\n"
                f"Recommendations: {critique.quick_wins}\n\n"
                f"TASK: Update the specification to address these issues. Snap all visuals to the 8px grid. Ensure 16px gutters."
            )

            spec_dict = await llm_json(
                prompt=refine_prompt,
                system=MODIFIER_SYSTEM_PROMPT,
                report_name=spec.report_name
            )
            return parse_report_spec(spec_dict, source_prompt=original_context)

        return spec

    async def generate_from_image(
        self, image_bytes: bytes, mime_type: str = "image/png"
    ) -> GenerateResponse:
        """Vision-to-PBIX flow with Specialist Refinement."""
        context = self.supervisor.start_run(metadata={"source": "image"})
        try:
            logger.info("Generating from image")

            # 1. Image Preprocessing
            processed_image = self._preprocess_image(image_bytes)

            # 2. Enhanced Vision Prompt
            vision_system_prompt = (
                f"{GENERATOR_SYSTEM_PROMPT}\n\n"
                "ADDITIONAL VISION INSTRUCTIONS:\n"
                "- Strictly follow the 'DHL Pattern' for layout.\n"
                "- Identify every visual component in the image.\n"
                "- Note the visual type and estimate its coordinates on a 1280x720 canvas.\n"
                "- Rewrite detected labels into full takeaway titles (8-12 words).\n"
                "- Ensure 16px margins and 16px gutters are maintained."
            )

            user_prompt = (
                "Analyse this image of a Power BI report. "
                "Recreate its layout as a report spec JSON matching the 1280x720 canvas."
            )

            spec_dict = await llm_json(
                prompt=user_prompt,
                system=vision_system_prompt,
                image_bytes=processed_image
            )
            spec = parse_report_spec(spec_dict, source_prompt="[from image]")
            context.add_artifact(producer="VisionDraft", data=spec)

            # 3. Brand DNA Extraction (Dynamic Theme)
            logger.info("Generator: Extracting Brand DNA from image")
            dna_prompt = (
                "Analyse this report image and extract the Brand DNA. "
                "Output a JSON object with: primary_color, secondary_color, background_color (Hex), and font_family."
            )
            try:
                dna = await llm_json(
                    prompt=dna_prompt,
                    image_bytes=processed_image,
                    response_model=BrandDNA
                )
                theme_json = self.theme_architect.generate_theme_json(dna)
                # Persist the theme file and update spec to reference it
                theme_file_path = self.theme_architect.persist_theme(theme_json, spec.report_name)
                spec.theme_path = str(theme_file_path)
                logger.info(f"Generator: Applied custom theme for {spec.report_name}")
            except Exception as e:
                logger.warning(f"Generator: Brand DNA extraction failed, using default theme. {e}")

            # 4. Specialist Review & Refinement
            spec = await self._refine_if_needed(spec, "[image input]")

            # 5. Template selection — defaults to DHL_EXECUTIVE for recreations
            template_selection = self.template_selector.select("[image recreation]")

            # 6. Phase 7 Optimization (via shared pipeline)
            response = await self._run_phase7_and_build(
                spec, context_str="[from image]", run_context=context, template_key=template_selection.template_key
            )
            self.supervisor.complete_run(context.run_id)
            return response
        except Exception as e:
            self.supervisor.fail_run(context.run_id, str(e))
            raise e

    async def generate_from_data_file(
        self, file_bytes: bytes, filename: str
    ) -> GenerateResponse:
        """Infer a report layout from a CSV/Excel schema."""
        context = self.supervisor.start_run(metadata={"source": "data_file", "filename": filename})
        try:
            logger.info("Generating from data file", extra={"filename": filename})
            schema_info = self._summarise_data_file(file_bytes, filename)

            # DataValidatorAgent: pre-generation data quality check
            quality_report = self.data_validator.validate(schema_info, filename)
            data_warnings = self.data_validator.to_warning_strings(quality_report)
            if not quality_report.passed:
                logger.warning(
                    f"DataValidatorAgent: {len(quality_report.issues)} issue(s) found in '{filename}'"
                )

            # TemplateSelectionAgent: infer the right layout from the filename + schema
            template_selection = await self.template_selector.select_async(
                f"Data report from {filename}"
            )

            visual_hints = suggest_visuals_from_schema(schema_info)
            user_prompt = (
                f"Create a Power BI report based on this data schema:\n{schema_info.get('summary', '')}\n\n"
                f"{visual_hints}"
            )
            spec_dict = await llm_json(
                prompt=user_prompt,
                system=GENERATOR_SYSTEM_PROMPT,
                report_name=filename[:50],
            )
            spec = parse_report_spec(spec_dict, source_prompt=f"[from data file: {filename}]")
            context.add_artifact(producer="DataDraft", data=spec)

            # Phase 7 Optimization (parity with generate_from_text)
            spec = await self._refine_if_needed(spec, f"[from data file: {filename}]")
            response = await self._run_phase7_and_build(
                spec,
                context_str=f"[data file: {filename}]",
                run_context=context,
                template_key=template_selection.template_key,
                extra_warnings=data_warnings,
            )
            self.supervisor.complete_run(context.run_id)
            return response
        except Exception as e:
            self.supervisor.fail_run(context.run_id, str(e))
            raise e

    async def generate_from_pbix(self, pbix_bytes: bytes) -> GenerateResponse:
        """Use an existing PBIX layout as a starting point."""
        context = self.supervisor.start_run(metadata={"source": "pbix"})
        try:
            import tempfile

            from backend.services.pbix_parser import parse_pbix

            with tempfile.NamedTemporaryFile(
                suffix=".pbix", dir=settings.upload_dir, delete=False
            ) as tmp:
                tmp.write(pbix_bytes)
                tmp_path = Path(tmp.name)

            try:
                existing = await parse_pbix(tmp_path)
            finally:
                tmp_path.unlink(missing_ok=True)

            summary = self._summarise_existing_report(existing)
            user_prompt = (
                f"Based on this existing Power BI report structure, "
                f"create an improved version:\n{summary}"
            )
            spec_dict = await llm_json(
                prompt=user_prompt,
                system=GENERATOR_SYSTEM_PROMPT,
                report_name=existing.report_name[:50]
            )
            spec = parse_report_spec(spec_dict, source_prompt="[from existing PBIX]")
            context.add_artifact(producer="PbixDraft", data=spec)

            # Phase 7 Optimization (parity with generate_from_text)
            spec = await self._refine_if_needed(spec, "[from existing PBIX]")
            response = await self._run_phase7_and_build(spec, context_str="[from existing PBIX]", run_context=context)
            self.supervisor.complete_run(context.run_id)
            return response
        except Exception as e:
            self.supervisor.fail_run(context.run_id, str(e))
            raise e

    async def modify_report(
        self, current_spec: ReportSpec, instructions: str
    ) -> GenerateResponse:
        """Iteratively refine a report layout and assemble a new PBIX."""
        context = self.supervisor.start_run(metadata={"source": "modify", "instructions": instructions})
        try:
            spec = await self.modify_spec(current_spec, instructions)
            response = await self._build_response_from_spec(spec, run_context=context)
            self.supervisor.complete_run(context.run_id)
            return response
        except Exception as e:
            self.supervisor.fail_run(context.run_id, str(e))
            raise e

    async def modify_spec(
        self, current_spec: ReportSpec, instructions: str
    ) -> ReportSpec:
        """Iteratively refine a report layout based on natural language instructions (Spec only)."""
        logger.info("Modifying report spec", extra={"instructions": instructions})

        user_prompt = (
            f"CURRENT SPECIFICATION:\n{current_spec.model_dump_json()}\n\n"
            f"MODIFICATION INSTRUCTIONS:\n{instructions}"
        )

        spec_dict = await llm_json(
            prompt=user_prompt,
            system=MODIFIER_SYSTEM_PROMPT,
            report_name=f"Modified_{current_spec.report_name}"
        )
        return parse_report_spec(spec_dict, source_prompt=f"Modify: {instructions}")

    def _preprocess_image(self, image_bytes: bytes) -> bytes:
        """Resize image to a maximum of 2048px on the longer dimension."""
        import io

        from PIL import Image

        try:
            img = Image.open(io.BytesIO(image_bytes))
            max_size = 2048

            if img.width > max_size or img.height > max_size:
                if img.width > img.height:
                    new_width = max_size
                    new_height = int(img.height * (max_size / img.width))
                else:
                    new_height = max_size
                    new_width = int(img.width * (max_size / img.height))

                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

                buf = io.BytesIO()
                # Maintain original format if possible, else PNG
                fmt = img.format or "PNG"
                img.save(buf, format=fmt)
                return buf.getvalue()
        except Exception as e:
            logger.warning(f"Image preprocessing failed: {e}")

        return image_bytes

    def _assess_vision_confidence(self, spec: ReportSpec) -> list[str]:
        """Assess confidence of the vision-to-spec conversion."""
        warnings = []
        total_area = 0
        canvas_area = 1280 * 720

        for page in spec.pages:
            for v in page.visuals:
                # Check if visual is within bounds
                if v.x < 0 or v.y < 0 or v.x + v.width > 1280 or v.y + v.height > 720:
                    warnings.append(f"Vision Confidence: Visual '{v.title}' partially out of bounds.")

                total_area += v.width * v.height

            # Heuristic: if visuals cover > 95% or < 5% of the canvas, confidence is low
            fill_pct = (total_area / canvas_area) * 100
            if fill_pct > 95:
                warnings.append("Vision Confidence: Layout appears overly crowded, may need manual adjustment.")
            if fill_pct < 5:
                warnings.append("Vision Confidence: Layout appears sparse, verify if all elements were captured.")

        if not spec.pages or all(not p.visuals for p in spec.pages):
            warnings.append("Vision Confidence: No visuals were identified in the image.")

        return warnings

    # ── Private: Phase 7 shared pipeline ─────────────────────────────────────

    async def _run_phase7_and_build(
        self,
        spec: ReportSpec,
        context_str: str,
        run_context: AgentRunContext,
        template_key: str = "DHL_EXECUTIVE",
        extra_warnings: list[str] | None = None,
    ) -> GenerateResponse:
        """
        Shared Phase 7 optimization pipeline — all generate_from_* methods funnel here.

        Sequential steps (each depends on the previous output):
          layout_tiler → title_engineer → dax_generator

        Parallel group (both depend only on measures, not each other):
          _populate_narrative ║ doc_agent.generate_dictionary

        Then build + assemble.
        """
        logger.info(f"Generator: Phase 7 Pass — context={context_str}, template={template_key}")

        # ── Sequential: foundation chain ─────────────────────────────────────
        spec = await self.layout_tiler.optimize_layout(spec, template_key=template_key)
        spec = await self.title_engineer.rewrite_titles(spec, context=context_str)

        dax_response = await self.dax_generator.generate_measures(spec)
        measures = dax_response.measures if hasattr(dax_response, "measures") else []
        logger.info(f"Generator: Generated {len(measures)} DAX measures")

        # ── Parallel: narrative + documentation (both need measures only) ─────
        async def _doc_task() -> None:
            try:
                doc_response = await self.doc_agent.generate_dictionary(spec, measures=measures)
                self._persist_documentation(spec, doc_response)
                logger.info("Generator: Documentation complete")
            except Exception as e:
                logger.warning(f"Generator: Documentation pass failed (non-blocking): {e}")

        t_parallel_start = time.perf_counter()
        await asyncio.gather(
            self._populate_narrative(spec, context_str, measures),
            _doc_task(),
        )
        logger.info(
            f"Generator: Narrative + Documentation completed in "
            f"{time.perf_counter() - t_parallel_start:.1f}s (parallel)"
        )

        return await self._build_response_from_spec(spec, run_context=run_context, extra_warnings=extra_warnings)

    # ── Private: build and validate ───────────────────────────────────────────

    async def _build_response_from_spec(self, spec: ReportSpec, run_context: AgentRunContext, extra_warnings: list[str] | None = None) -> GenerateResponse:
        # Overlap detection and resolution
        for page in spec.pages:
            overlaps = GeometryTool.detect_overlaps(page)
            if overlaps:
                logger.warning(
                    f"Overlaps detected on page '{page.display_name}', applying Deterministic Tiling Fallback",
                    extra={"overlap_count": len(overlaps)},
                )
                GeometryTool.apply_hero_row_tiling(page.visuals)

        warnings = validate_report_spec(spec)
        if extra_warnings:
            warnings.extend(extra_warnings)
            warnings = list(dict.fromkeys(warnings))

        # ContrastAuditAgent: WCAG AA check — warnings only, never blocks assembly
        try:
            theme = load_theme(spec.theme_path) if spec.theme_path else {}
            contrast_result = self.contrast_auditor.audit(spec, theme)
            contrast_warnings = self.contrast_auditor.to_warning_strings(contrast_result)
            if contrast_warnings:
                logger.info(
                    f"ContrastAuditAgent: {len(contrast_warnings)} accessibility warning(s)"
                )
                warnings.extend(contrast_warnings)
        except Exception as e:
            logger.warning(f"ContrastAuditAgent failed (non-blocking): {e}")

        # Quality Gate — surfaces LLM-detected issues as warnings without blocking assembly
        try:
            qa_output = await self.quality_gate.run(WorkerInput(context=run_context, params=spec))
            if not qa_output.error and qa_output.result:
                qa_result = qa_output.result
                qa_issues = qa_result.issues
                qa_score = qa_result.quality_score
                if qa_issues:
                    logger.info(f"Quality Gate score: {qa_score}, issues: {qa_issues}")
                    warnings.extend([f"QA: {issue}" for issue in qa_issues])
        except Exception as e:
            logger.warning(f"Quality Gate review failed (non-blocking): {e}")

        output_path = assemble_pbix(spec, self.output_dir)

        # Spec persistence
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        spec_filename = f"{spec.report_name}_spec_{timestamp}.json"
        spec_path = safe_output_path(self.output_dir, spec_filename, ".json")
        try:
            with open(spec_path, "w") as f:
                f.write(spec.model_dump_json(indent=2))
        except Exception as e:
            logger.warning(f"Failed to persist report spec: {e}")

        return GenerateResponse(
            report_spec=spec,
            output_path=str(output_path),
            warnings=warnings,
        )

    def _summarise_data_file(self, file_bytes: bytes, filename: str) -> dict:
        """Return a structured schema description for analysis and prompting."""
        import io

        import pandas as pd

        ext = Path(filename).suffix.lower()
        try:
            if ext == ".csv":
                df = pd.read_csv(io.BytesIO(file_bytes), nrows=100)
            else:
                df = pd.read_excel(io.BytesIO(file_bytes), nrows=100)

            columns = []
            for col in df.columns[:50]:
                dtype = str(df[col].dtype)
                cardinality = df[col].nunique()

                # Simple type classification
                col_lower = str(col).lower()
                if "datetime" in dtype or any(k in col_lower for k in ["date", "month", "year", "period"]):
                    ctype = "datetime"
                elif "float" in dtype or "int" in dtype:
                    ctype = "number"
                elif "bool" in dtype:
                    ctype = "boolean"
                else:
                    ctype = "text"

                columns.append({
                    "name": col,
                    "type": ctype,
                    "native_dtype": dtype,
                    "cardinality": cardinality
                })

            summary_lines = [f"- {c['name']} ({c['type']}, cardinality: {c['cardinality']})" for c in columns]
            return {
                "summary": "\n".join(summary_lines),
                "columns": columns,
                "row_count_sample": len(df)
            }
        except Exception as exc:
            logger.warning(
                "Could not parse data file for schema", extra={"exc": str(exc)}
            )
            return {
                "summary": f"Data file: {filename} (could not parse schema)",
                "columns": [],
                "row_count_sample": 0
            }

    def _summarise_existing_report(self, report) -> str:
        lines = [f"Report: {report.report_name}", f"Pages: {len(report.pages)}"]
        for page in report.pages:
            lines.append(f"  Page: {page.display_name} ({page.visual_count} visuals)")
            for v in page.visuals:
                lines.append(f"    - {v.visual_type}: {v.title}")
        return "\n".join(lines)
