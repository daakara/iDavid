
from pydantic import BaseModel

class LayoutSlot(BaseModel):
    name: str
    x: int
    y: int
    width: int
    height: int
    types: list[str] = ["any"]  # Restrict to valid VisualType values (or "any")

class LayoutSkeleton(BaseModel):
    name: str
    description: str
    slots: list[LayoutSlot]

# ── Gold Standard: DHL EXECUTIVE DASHBOARD ───────────────────────────────────
# Following the DHL Pattern: Hero Row (Top), Insight Bar, 2-column Main Content.
DHL_EXECUTIVE = LayoutSkeleton(
    name="DHL_EXECUTIVE_DASHBOARD",
    description="High-end performance dashboard with Hero KPIs and Insight Bar.",
    slots=[
        # Hero KPI Row (y=16 to 136)
        LayoutSlot(name="KPI_1", x=16,   y=16, width=200, height=120, types=["card", "kpi", "gauge"]),
        LayoutSlot(name="KPI_2", x=232,  y=16, width=200, height=120, types=["card", "kpi", "gauge"]),
        LayoutSlot(name="KPI_3", x=448,  y=16, width=200, height=120, types=["card", "kpi", "gauge"]),
        LayoutSlot(name="KPI_4", x=664,  y=16, width=200, height=120, types=["card", "kpi", "gauge"]),
        LayoutSlot(name="KPI_5", x=880,  y=16, width=200, height=120, types=["card", "kpi", "gauge"]),
        # Global Slicer Panel (Top-Right)
        LayoutSlot(name="GLOBAL_SLICERS", x=1096, y=16, width=168, height=120, types=["slicer"]),
        # Insight Bar — uses card/multiRowCard (the only valid VisualType text containers)
        LayoutSlot(name="INSIGHT_BAR", x=16, y=152, width=1248, height=60, types=["card", "multiRowCard"]),
        # Main Content Row 1 (y=228 to 458)
        LayoutSlot(name="CHART_1", x=16,  y=228, width=616, height=230, types=["barChart", "columnChart", "lineChart", "areaChart", "donutChart", "pieChart", "waterfallChart"]),
        LayoutSlot(name="CHART_2", x=648, y=228, width=616, height=230, types=["barChart", "columnChart", "lineChart", "areaChart", "donutChart", "pieChart", "scatterChart"]),
        # Main Content Row 2 (y=474 to 704)
        LayoutSlot(name="CHART_3", x=16,  y=474, width=616, height=230, types=["barChart", "columnChart", "lineChart", "areaChart", "treemap", "filledMap", "map"]),
        LayoutSlot(name="CHART_4", x=648, y=474, width=616, height=230, types=["matrix", "tableEx", "barChart", "columnChart", "treemap", "filledMap", "scatterChart"]),
    ]
)

# ── Analyst Deep-Dive Template ────────────────────────────────────────────────
# Focused on high-density data exploration: slicer rail, wide matrix, detail charts.
DEEP_DIVE_ANALYST = LayoutSkeleton(
    name="DEEP_DIVE_ANALYST",
    description="High-density analyst view with slicer rail and drillable matrix.",
    slots=[
        # Left Slicer Rail (x=0 to 160)
        LayoutSlot(name="SLICER_1", x=16, y=16,  width=144, height=120, types=["slicer"]),
        LayoutSlot(name="SLICER_2", x=16, y=152, width=144, height=120, types=["slicer"]),
        LayoutSlot(name="SLICER_3", x=16, y=288, width=144, height=120, types=["slicer"]),
        LayoutSlot(name="SLICER_4", x=16, y=424, width=144, height=200, types=["slicer"]),
        # Primary KPI Cards (top strip, right of slicer rail)
        LayoutSlot(name="KPI_1", x=176, y=16, width=168, height=100, types=["card", "kpi"]),
        LayoutSlot(name="KPI_2", x=360, y=16, width=168, height=100, types=["card", "kpi"]),
        LayoutSlot(name="KPI_3", x=544, y=16, width=168, height=100, types=["card", "kpi"]),
        LayoutSlot(name="KPI_4", x=728, y=16, width=168, height=100, types=["card", "kpi"]),
        LayoutSlot(name="KPI_5", x=912, y=16, width=168, height=100, types=["card", "kpi"]),
        LayoutSlot(name="KPI_6", x=1096,y=16, width=168, height=100, types=["card", "kpi"]),
        # Wide Matrix / Detail Table (primary content)
        LayoutSlot(name="MATRIX_MAIN", x=176, y=132, width=1088, height=264, types=["matrix", "tableEx"]),
        # Trend Chart
        LayoutSlot(name="TREND_CHART", x=176, y=412, width=528, height=292, types=["lineChart", "areaChart", "columnChart"]),
        # Distribution / Breakdown Chart
        LayoutSlot(name="BREAKDOWN_CHART", x=720, y=412, width=544, height=292, types=["barChart", "treemap", "scatterChart", "waterfallChart"]),
    ]
)

# ── Mobile-Optimized Template ─────────────────────────────────────────────────
# Single-column vertical flow for Power BI Mobile (360×780px viewport).
MOBILE_OPTIMIZED = LayoutSkeleton(
    name="MOBILE_OPTIMIZED",
    description="Single-column vertical layout optimized for Power BI Mobile app.",
    slots=[
        # Mobile canvas is 360×780 — single column, stacked
        LayoutSlot(name="SLICER",   x=8,  y=8,   width=344, height=56,  types=["slicer"]),
        LayoutSlot(name="KPI_1",    x=8,  y=72,  width=164, height=100, types=["card", "kpi"]),
        LayoutSlot(name="KPI_2",    x=180,y=72,  width=172, height=100, types=["card", "kpi"]),
        LayoutSlot(name="CHART_1",  x=8,  y=180, width=344, height=200, types=["lineChart", "areaChart", "columnChart", "barChart"]),
        LayoutSlot(name="CHART_2",  x=8,  y=388, width=344, height=200, types=["barChart", "donutChart", "treemap"]),
        LayoutSlot(name="KPI_3",    x=8,  y=596, width=164, height=100, types=["card", "kpi"]),
        LayoutSlot(name="KPI_4",    x=180,y=596, width=172, height=100, types=["card", "kpi"]),
    ]
)

TEMPLATES = {
    "DHL_EXECUTIVE": DHL_EXECUTIVE,
    "DEEP_DIVE_ANALYST": DEEP_DIVE_ANALYST,
    "MOBILE_OPTIMIZED": MOBILE_OPTIMIZED,
}
