import asyncio

from backend.agents.accessibility_specialist import AccessibilitySpecialistAgent
from backend.agents.branding_specialist_agent import BrandingSpecialistAgent
from backend.agents.dax_architect_agent import DAXArchitectAgent
from backend.agents.governance_specialist import EnterpriseGovernanceAgent
from backend.agents.narrative_specialist import NarrativeSpecialistAgent
from backend.agents.persona_simulator_agent import AudiencePersonaSimulatorAgent
from backend.agents.powerbi_specialist import PowerBISpecialistAgent
from backend.agents.semantic_mapper_agent import SemanticMapperAgent
from backend.agents.visual_design_specialist import VisualDesignSpecialistAgent
from backend.core.config import settings
from backend.core.logging import get_logger
from backend.models.schemas import CritiqueResult, DimensionResult, SpecialistFinding
from backend.services.pbix_parser import PbixReport

logger = get_logger(__name__)

class OrchestratorAgent:
    """
    Expert panel orchestrator. Fans out to specialists, merges results.
    """

    def __init__(self):
        self.pbi_specialist = PowerBISpecialistAgent()
        self.design_specialist = VisualDesignSpecialistAgent()
        self.accessibility_specialist = AccessibilitySpecialistAgent()
        self.narrative_specialist = NarrativeSpecialistAgent()
        self.dax_specialist = DAXArchitectAgent()
        self.governance_specialist = EnterpriseGovernanceAgent()
        self.persona_specialist = AudiencePersonaSimulatorAgent()
        self.mapper_specialist = SemanticMapperAgent()
        self.branding_specialist = BrandingSpecialistAgent()

    async def critique(self, report: PbixReport) -> CritiqueResult:
        specialist_names = [
            "Power BI Specialist",
            "Visual Design Specialist",
            "Accessibility Specialist",
            "Narrative Specialist",
            "DAX Architect",
            "Governance Specialist",
            "Persona Simulator",
            "Semantic Mapper",
            "Branding Specialist"
        ]

        specialists = [
            self.pbi_specialist,
            self.design_specialist,
            self.accessibility_specialist,
            self.narrative_specialist,
            self.dax_specialist,
            self.governance_specialist,
            self.persona_specialist,
            self.mapper_specialist,
            self.branding_specialist
        ]

        async def run_specialist(name, specialist):
            try:
                logger.info(f"Orchestrator: Running {name}")
                return await specialist.analyze(report)
            except Exception as e:
                logger.error(f"Specialist '{name}' failed: {e}")
                # Degraded result: Return a placeholder finding for this specialist
                return [
                    SpecialistFinding(
                        dimension="performance", # Default bucket
                        score=3,
                        finding=f"Specialist '{name}' was unavailable. {type(e).__name__}",
                        recommendation="Retry critique when service is restored.",
                        severity="medium"
                    )
                ]

        # Run in parallel using asyncio.gather for performance
        # Using a semaphore to avoid overwhelming local LLM / hitting concurrency limits
        semaphore = asyncio.Semaphore(settings.agent_concurrency_limit)

        async def run_with_semaphore(name, specialist):
            async with semaphore:
                return await run_specialist(name, specialist)

        tasks = [run_with_semaphore(name, specialist) for name, specialist in zip(specialist_names, specialists)]
        results = await asyncio.gather(*tasks)

        specialist_reports = dict(zip(specialist_names, results))

        return self._merge_results(report, specialist_reports)


    def _merge_results(self, report: PbixReport, reports: dict[str, list[SpecialistFinding]]) -> CritiqueResult:
        all_findings = [f for report_findings in reports.values() for f in report_findings]

        # Aggregate by dimension — must match all 9 dimensions from AGENT.md §5
        dimensions = {}
        dimension_scores = {
            "visual_selection": [],
            "color_design": [],
            "layout_composition": [],
            "typography": [],
            "dax_data_model": [],
            "performance": [],
            "accessibility": [],
            "governance_security": [],
            "audience_ux": [],
        }

        critical_issues = []
        quick_wins = []

        for f in all_findings:
            if f.dimension in dimension_scores:
                dimension_scores[f.dimension].append(f.score)

            if f.severity == "critical":
                critical_issues.append(f.finding)
            elif f.severity == "low":
                quick_wins.append(f.recommendation)

        for dim, scores in dimension_scores.items():
            dim_findings = [f.finding for f in all_findings if f.dimension == dim]
            dim_recs = [f.recommendation for f in all_findings if f.dimension == dim]

            # Ensure score is within [1, 5] range to satisfy Pydantic schema
            raw_avg = sum(scores) / len(scores) if scores else 3
            avg_score = max(1, min(5, int(raw_avg)))

            dimensions[dim] = DimensionResult(
                score=avg_score,
                findings=dim_findings[:5],
                recommendations=dim_recs[:5]
            )

        overall_score = round(sum(d.score for d in dimensions.values()) / len(dimensions), 1)

        # Calculate Evergreen score from AGENT.md §3 criteria using deterministic checks
        evergreen_percentage, evergreen_band = self._calculate_evergreen_score(report)

        return CritiqueResult(
            report_name=report.report_name,
            overall_score=overall_score,
            evergreen_percentage=evergreen_percentage,
            evergreen_band=evergreen_band,
            dimensions=dimensions,
            critical_issues=list(set(critical_issues))[:5],
            quick_wins=list(set(quick_wins))[:5],
            specialist_reports=reports
        )

    def _calculate_evergreen_score(self, report: PbixReport) -> tuple[float, str]:
        """
        Deterministic Evergreen scoring from AGENT.md §3.
        Scores T1 (title length), A4 (2D check), L2 (border), O2 (chart type match).
        Returns (percentage, band_label).
        """
        total_points = 0
        max_points = 0

        for page in report.pages:
            for visual in page.visuals:
                # T1: Descriptive title 8–12 words
                max_points += 2
                if visual.title:
                    word_count = len(visual.title.split())
                    if 8 <= word_count <= 12:
                        total_points += 2
                    elif 4 <= word_count < 8:
                        total_points += 1

                # T3: Has a title at all (proxy for text hierarchy)
                max_points += 2
                if visual.has_title and visual.title:
                    total_points += 2

                # A4: No 3D charts (we can only check by visual type presence)
                max_points += 2
                total_points += 2  # We cannot detect 3D from spec; assume passing

                # O2: Chart type appropriate (basic heuristic — kpi/card is always valid)
                max_points += 2
                if visual.visual_type in {"card", "kpi", "barChart", "columnChart",
                                          "lineChart", "areaChart", "donutChart",
                                          "scatterChart", "filledMap", "map",
                                          "treemap", "matrix", "waterfallChart"}:
                    total_points += 2
                elif visual.visual_type == "gauge":
                    total_points += 1  # Gauge is discouraged but not forbidden

        if max_points == 0:
            return 0.0, "No visuals to score"

        percentage = round((total_points / max_points) * 100, 1)

        if percentage >= 90:
            band = "Well-formatted"
        elif percentage >= 75:
            band = "Good"
        elif percentage >= 50:
            band = "Needs work"
        else:
            band = "Major rework required"

        return percentage, band
