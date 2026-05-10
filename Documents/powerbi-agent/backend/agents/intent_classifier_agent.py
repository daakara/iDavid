"""
agents/intent_classifier_agent.py — Structured extraction of report intent from user prompt.

Replaces the free-text _plan_report_narrative() with a structured GenerationBrief
that drives both template selection and the LLM generation prompt.

AGENT.md §2.9: "Audience-centric design: Deliver information relevant to the specific
reader. Eliminate or reduce jargon for non-technical audiences."

AGENT.md §6.1: Generation workflow starts with a Planning Pass (Skeleton selection
based on intent). This agent IS that planning pass, structured.

Output:
  GenerationBrief — passed to generator_agent as the authority on:
    - Which template to use
    - What domain context to inject into the LLM prompt
    - What KPIs are required (explicit or inferred)
    - What pages are needed and their focus
    - What audience precision level to use
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from backend.agents.base_worker import BaseWorker
from backend.core.config import settings
from backend.core.logging import get_logger
from backend.core.templates import TEMPLATES
from backend.models.agent_context import WorkerInput, WorkerOutput
from backend.services.llm_service import llm_json

logger = get_logger(__name__)


class GenerationBrief(BaseModel):
    """Structured output of the intent classification pass."""

    # Domain and audience
    domain: Literal["sales", "hr", "finance", "operations", "retail", "marketing", "it", "logistics", "healthcare", "education", "custom"]
    audience: Literal["executive", "analyst", "operational", "mobile"]

    # Report structure
    template_key: str = Field(default="DHL_EXECUTIVE")
    page_count: int = Field(default=1, ge=1, le=8)
    page_focus: list[str] = Field(default_factory=list)  # e.g. ["Overview", "Trends", "Detail"]

    # Content
    required_kpis: list[str] = Field(default_factory=list)    # e.g. ["TotalRevenue", "Headcount"]
    key_dimensions: list[str] = Field(default_factory=list)    # e.g. ["Region", "Product", "Month"]
    time_horizon: str = Field(default="monthly")               # "daily", "monthly", "quarterly", "annual"

    # Narrative guidance
    primary_question: str = Field(default="")   # "How is revenue performing vs target?"
    tone: Literal["formal", "casual"] = "formal"

    # Derived
    enriched_prompt: str = Field(default="")  # Augmented prompt to send to generator LLM


_SYSTEM_PROMPT = """
You are a Power BI Report Experience Designer. Given a user's report request, extract a
structured GenerationBrief that will guide the AI report generator.

Domain options: sales, hr, finance, operations, retail, marketing, it, logistics, healthcare, education, custom
Audience:
  - "executive": C-suite, board, management. Wants KPIs, trends, variance. No jargon.
  - "analyst": Data team, FP&A. Wants drill-down, matrices, filters, granular detail.
  - "operational": Field teams, supervisors. Wants current status, alerts, task tracking.
  - "mobile": For mobile device consumption.

Template selection rules:
  - DHL_EXECUTIVE for executive audience or any KPI/overview/summary request
  - DEEP_DIVE_ANALYST for analyst audience or drill/matrix/detail requests
  - MOBILE_OPTIMIZED ONLY if user explicitly mentions mobile/phone/app

Page focus: 1-page → ["Executive Summary"]. 2-pages → ["Overview", "Detail"].
3+ pages → derive from domain: Finance = ["P&L", "Balance Sheet", "Cash Flow"].

Required KPIs: infer the 3-5 most important metrics for this domain.
Key dimensions: infer the natural grouping dimensions (Region, Month, Product, etc).

Return ONLY a JSON object matching the GenerationBrief schema above.
"""

# ── Domain defaults (used as fallback when LLM is in fast mode) ─────────────

_DOMAIN_DEFAULTS: dict[str, dict] = {
    "sales": {
        "required_kpis": ["TotalRevenue", "UnitsSold", "AvgOrderValue", "NewCustomers"],
        "key_dimensions": ["Region", "Product", "Month", "SalesRep"],
        "page_focus": ["Sales Overview", "Regional Breakdown", "Product Performance"],
    },
    "hr": {
        "required_kpis": ["Headcount", "AttritionRate", "TimeToHire", "EngagementScore"],
        "key_dimensions": ["Department", "Location", "JobGrade", "Month"],
        "page_focus": ["Workforce Overview", "Attrition Analysis", "Recruitment Pipeline"],
    },
    "finance": {
        "required_kpis": ["Revenue", "GrossProfit", "NetIncome", "EBITDA", "CashBalance"],
        "key_dimensions": ["CostCenter", "Quarter", "BusinessUnit"],
        "page_focus": ["P&L Summary", "Budget vs Actual", "Cash Flow"],
    },
    "operations": {
        "required_kpis": ["OnTimeDelivery", "CycleTime", "DefectRate", "Utilization"],
        "key_dimensions": ["Plant", "Line", "Shift", "Week"],
        "page_focus": ["Operations Overview", "SLA Performance", "Bottleneck Analysis"],
    },
    "retail": {
        "required_kpis": ["SalesPerSqFt", "InventoryTurnover", "BasketSize", "FootFall"],
        "key_dimensions": ["Store", "Category", "Week", "Channel"],
        "page_focus": ["Store Performance", "Category Mix", "Inventory Health"],
    },
    "marketing": {
        "required_kpis": ["LeadVolume", "ConversionRate", "CostPerLead", "CAC", "ROI"],
        "key_dimensions": ["Channel", "Campaign", "Month", "Segment"],
        "page_focus": ["Campaign Overview", "Channel Mix", "Conversion Funnel"],
    },
    "logistics": {
        "required_kpis": ["FreightCost", "OnTimeShipment", "DamageRate", "WarehouseUtil"],
        "key_dimensions": ["Carrier", "Route", "Origin", "Destination"],
        "page_focus": ["Shipping Efficiency", "Cost Analysis", "Warehouse Status"],
    },
    "healthcare": {
        "required_kpis": ["PatientVolume", "AvgStayLength", "ReadmissionRate", "PatientSat"],
        "key_dimensions": ["Department", "Doctor", "InsuranceType", "Month"],
        "page_focus": ["Clinical Outcomes", "Operational Metrics", "Patient Demographics"],
    },
    "education": {
        "required_kpis": ["GraduationRate", "Enrollment", "AvgGPA", "Attendance"],
        "key_dimensions": ["GradeLevel", "Subject", "Teacher", "Semester"],
        "page_focus": ["Academic Performance", "Enrollment Trends", "Student Engagement"],
    },
}


class IntentClassifierInput(BaseModel):
    prompt: str
    page_count: int = 1


class IntentClassifierAgent(BaseWorker[IntentClassifierInput, GenerationBrief]):
    """
    Classifies user prompt into a structured GenerationBrief.
    Replaces the free-text _plan_report_narrative() in GeneratorAgent.
    """

    async def run(self, input_data: WorkerInput[IntentClassifierInput]) -> WorkerOutput[GenerationBrief]:
        """
        Implementation of the BaseWorker contract.
        """
        try:
            brief = await self.classify(input_data.params.prompt, input_data.params.page_count)
            input_data.context.add_artifact(producer="IntentClassifier", data=brief)
            return WorkerOutput(result=brief)
        except Exception as e:
            logger.error(f"IntentClassifierAgent failed: {e}")
            return WorkerOutput(error=str(e))

    async def classify(self, prompt: str, page_count: int = 1) -> GenerationBrief:
        """
        Classify the prompt into a GenerationBrief.
        Falls back to keyword defaults if LLM is unavailable or in fast mode.
        """
        if settings.gen_fast_mode:
            return self._fast_classify(prompt, page_count)

        logger.info("IntentClassifierAgent: Classifying prompt intent")
        try:
            user_msg = (
                f"USER REQUEST: {prompt}\n"
                f"DESIRED PAGE COUNT: {page_count}\n\n"
                "Extract the GenerationBrief."
            )
            brief = await llm_json(
                prompt=user_msg,
                system=_SYSTEM_PROMPT,
                report_name="intent_classification",
                response_model=GenerationBrief,
            )

            # Validate template key
            if brief.template_key not in TEMPLATES:
                brief.template_key = "DHL_EXECUTIVE"

            # Clamp page_count to user's requested value
            brief.page_count = page_count

            # Enrich the prompt with structured context
            brief.enriched_prompt = self._build_enriched_prompt(prompt, brief)

            logger.info(
                f"IntentClassifierAgent: domain={brief.domain}, audience={brief.audience}, "
                f"template={brief.template_key}, kpis={brief.required_kpis}"
            )
            return brief

        except Exception as e:
            logger.warning(f"IntentClassifierAgent: LLM failed ({e}), using keyword fallback")
            return self._fast_classify(prompt, page_count)

    def _fast_classify(self, prompt: str, page_count: int) -> GenerationBrief:
        """
        Keyword-based fallback classification. No LLM, instant.
        """
        lower = prompt.lower()

        # Domain detection
        domain = "custom"
        domain_scores = {
            "sales": sum(1 for k in ["sale", "revenue", "customer", "product", "pipeline"] if k in lower),
            "hr": sum(1 for k in ["hr", "human resource", "employee", "headcount", "attrition", "hire"] if k in lower),
            "finance": sum(1 for k in ["finance", "p&l", "profit", "budget", "cash", "income", "ebitda"] if k in lower),
            "operations": sum(1 for k in ["operation", "supply chain", "inventory", "sla", "defect", "utilization"] if k in lower),
            "retail": sum(1 for k in ["retail", "store", "inventory", "basket", "footfall"] if k in lower),
            "marketing": sum(1 for k in ["marketing", "campaign", "lead", "conversion", "roi", "cac"] if k in lower),
            "logistics": sum(1 for k in ["logistics", "freight", "shipping", "warehouse", "carrier", "route"] if k in lower),
            "healthcare": sum(1 for k in ["healthcare", "patient", "clinical", "hospital", "doctor", "medical"] if k in lower),
            "education": sum(1 for k in ["education", "student", "school", "academic", "enrollment", "gpa", "teacher"] if k in lower),
        }
        best = max(domain_scores, key=domain_scores.get)
        if domain_scores[best] > 0:
            domain = best

        # Audience detection
        audience = "executive"
        if any(k in lower for k in ["analyst", "analysis", "deep dive", "drill", "detail", "granular"]):
            audience = "analyst"
        elif any(k in lower for k in ["mobile", "phone", "tablet", "app"]):
            audience = "mobile"

        # Template
        template_key = (
            "MOBILE_OPTIMIZED" if audience == "mobile"
            else "DEEP_DIVE_ANALYST" if audience == "analyst"
            else "DHL_EXECUTIVE"
        )

        # Page focus
        defaults = _DOMAIN_DEFAULTS.get(domain, {})
        page_focus_all = defaults.get("page_focus", ["Overview"])
        page_focus = page_focus_all[:page_count]

        brief = GenerationBrief(
            domain=domain,  # type: ignore[arg-type]
            audience=audience,  # type: ignore[arg-type]
            template_key=template_key,
            page_count=page_count,
            page_focus=page_focus,
            required_kpis=defaults.get("required_kpis", []),
            key_dimensions=defaults.get("key_dimensions", []),
            time_horizon="monthly",
            primary_question=f"How is {domain} performing?",
        )
        brief.enriched_prompt = self._build_enriched_prompt(prompt, brief)
        return brief

    def _build_enriched_prompt(self, original_prompt: str, brief: GenerationBrief) -> str:
        """
        Augments the user prompt with the structured brief to guide the generator LLM.
        This is what gets sent to GENERATOR_SYSTEM_PROMPT instead of the raw prompt.
        """
        kpi_str = ", ".join(brief.required_kpis) if brief.required_kpis else "key business metrics"
        dim_str = ", ".join(brief.key_dimensions) if brief.key_dimensions else "relevant dimensions"
        page_str = " → ".join(brief.page_focus) if brief.page_focus else "Overview"

        return (
            f"USER REQUEST: {original_prompt}\n\n"
            f"CLASSIFICATION:\n"
            f"  Domain: {brief.domain} | Audience: {brief.audience}\n"
            f"  Template: {brief.template_key}\n"
            f"  Pages: {brief.page_count} ({page_str})\n"
            f"  Time horizon: {brief.time_horizon}\n\n"
            f"REQUIRED KPIs (MUST appear as KPI cards in Hero Row): {kpi_str}\n"
            f"KEY DIMENSIONS (use for chart axes and slicers): {dim_str}\n"
            f"PRIMARY BUSINESS QUESTION: {brief.primary_question or original_prompt}\n\n"
            f"Apply the {brief.template_key} layout. Audience is {brief.audience} — "
            f"{'use plain language, KPIs front and centre' if brief.audience == 'executive' else 'include detailed breakdown visuals and drill-through filters'}."
        )
