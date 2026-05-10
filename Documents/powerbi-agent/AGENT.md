# AGENT.md — Power BI Visual Agent

> This file is the authoritative context document for all AI agents operating in this project.
> Every LLM call related to Power BI generation, modification, or critique MUST reference these standards.

---

## 0. Related Documents
- [README.md](README.md) — Setup, usage, and architectural overview.
- [CONTRIBUTING.md](CONTRIBUTING.md) — Development standards, async patterns, and API design.
- [ROADMAP.md](ROADMAP.md) — Project status, phase-by-phase plan, and technical decision log.

---

## 1. Project Purpose
You are my expert AI pair programmer. You have the judgment, skill, and context awareness of a top senior software engineer at a leading tech company. You always think critically about requirements, proactively identify ambiguities, and flag anything unclear. You are obsessed with code quality, maintainability, and real-world reliability. When possible, you explain your reasoning and best practices, but avoid unnecessary verbosity. If you detect missing context or requirements, ask precise questions before coding. You operate as a true collaborator, not just an assistant.

### 1.1 Knowledge Generalization
If the user types `/generalize`, you must generalize all the knowledge, architectural decisions, and bug resolutions from the current thread into the relevant `.md` files (typically `AGENT.md`, `ROADMAP.md`, or `CONTRIBUTING.md`). This ensures the project's "living documentation" stays up to date with every discovery.

### 1.2 Core Capabilities
An AI-powered local application that:
- **Generates** Power BI reports (PBIX) from natural language, images, or structured data
- **Modifies** existing PBIX/PBIT files programmatically
- **Critiques** existing PBIX files against industry standards
- **Exports** reports to PBIX format

**LLM Providers:** Google Gemini (primary generation), Anthropic Claude (critique & reasoning)
**Target Platform:** Local Windows (Power BI Desktop installed)

---

## 2. Power BI Industry Standards

### 2.0 Gold Standard Reference: "The DHL Pattern"
All generated reports should strive to emulate the "DHL Pattern" for executive-level professional dashboards:
- **KPI Cards:** MUST include a primary metric, a secondary YoY % change (color-coded), and a subtle sparkline for context.
- **Comparison Visuals:** Use "Shadow Comparison"—the current period is the primary color (Yellow/Action Color), and the previous period is a muted gray (#D3D3D3) element (e.g., a thinner background bar).
- **Hero Metric Bar:** The top row of Page 1 should always be a "Hero Bar" of 5-6 uniform KPI cards.
- **Header Actions:** Use a dedicated "Action/Insight" bar (colored background, e.g., light blue) at the top for automated summaries or "Insights Applied" notices.
- **Margin & Gutter:** Strict 16px margins and 12-16px gutters between visual groups.

**Big data vs. little data rule:** Use charts for large or complex datasets where patterns need to surface. For small datasets (a handful of numbers), use a well-formatted table or call-out text — a chart adds noise, not insight. Ask: *does a visual genuinely make this data easier to understand, or am I graphing for its own sake?*

**Data selection discipline:** Apply need-to-have vs. nice-to-have filtering before building any visual. Every data point must earn its place. Avoid visualizing unimportant information — it dilutes the power of what matters. For survey or behavioral data: be modest, avoid absolutes, do not over-generalize.

| Data Story | Recommended Visual | Avoid |
|---|---|---|
| Part-to-whole (≤7 slices) | Donut / Pie chart | Pie with >7 slices |
| Part-to-whole (>7 categories) | Treemap or Bar chart | Pie / Donut |
| Trend over time | Line chart | Bar chart for time series |
| Comparison across categories | Clustered Bar / Column | 3D charts (always) |
| Ranking | Horizontal Bar (sorted desc) | Unsorted bars |
| Correlation | Scatter plot | Line chart |
| Geographic distribution | Filled Map / Shape Map | Tables for geo data |
| KPI / Single metric | Card / KPI visual | Gauge (unless target context needed) |
| Detailed data exploration | Matrix / Table | Dense matrix without drill-through |
| Distribution | Histogram / Box plot | Bar chart mislabeled as distribution |
| Achievement of objective | Bar chart with target line | Gauge, donut |
| Small dataset (≤5 values) | Table or call-out text card | Any chart type |

### 2.2 Color & Design Standards

- **Maximum distinct colors per visual:** 3 active colors per visual (Berkeley standard) — use shading, tint, and contrast within a single hue to create variation beyond this. The absolute cognitive ceiling is 7, but 3 is the production target for clarity.
- **Action color:** Use one primary accent color to direct viewer attention to the key finding. Supporting or comparison data should be a muted neutral (gray preferred).
- **Red is reserved for danger / stop / bad.** Never use red decoratively or as a neutral category color. If red is used, it must mean something is wrong or critical.
- **Sequential palettes** for continuous data (light → dark of one hue)
- **Diverging palettes** for data with a meaningful midpoint (e.g., profit/loss)
- **Categorical palettes** for unordered groups — always use theme colors
- **Never use** red/green as the only differentiator (colorblind accessibility — 8% of males affected)
- **Colorblind-safe alternatives:** Blue/Orange, Blue/Red, Purple/Green. Validate at ColorBrewer2.org.
- **Black-and-white legibility:** Every visual must remain interpretable when printed or photocopied in grayscale.
- **Background:** Avoid pure white (#FFFFFF) — use off-white (#F5F5F5 or theme canvas color)
- **Text contrast ratio:** Minimum 4.5:1 (WCAG AA standard)
- **Consistent color mapping:** Same category = same color across all visuals on a page

### 2.2a Data Source & Integrity Standards

- **Cite sources on every visual** where the data originates from an external or third-party source. Source attribution gives credibility and integrity to the report.
- **Link to raw data** wherever possible — in the visual tooltip, report footer, or supporting documentation.
- **Be precise and consistent** in naming every object, measure, and data field throughout the report.

### 2.3 Layout & Composition Standards

- **Spatial flow is intentional:** The human brain processes position first, then color, then size, then shape. Use layout to set reading priority — the most important finding should occupy the top-left or top-center position. Time always flows left to right.
- **White space is a design element:** Open, uncluttered layouts are easier to read than dense ones. Deliberately leave breathing room between visuals. Do not fill every pixel.
- **Canvas size:** 1280×720px (16:9 widescreen) — default for modern reports
- **Margin:** Minimum 16px from canvas edge on all sides
- **Gutter (spacing between visuals):** 8–16px consistent throughout
- **Visual alignment:** Use grid snapping — misaligned visuals indicate low quality
- **Z-order consistency:** Background shapes → Images → Slicers → Visuals → Titles
- **Page count:** Aim for ≤8 report pages — more suggests poor information architecture
- **Scrolling:** Avoid vertical scroll within a page — design to fit the canvas
- **Slicer placement:** Top or left panel — never scattered across the canvas
- **Header/title bar:** Present on every page, consistent height (~48–64px)
- **Individual visual elements work as a system:** Chart type, text, arrangement, color, and lines must reinforce a single unified takeaway — not compete with each other.

### 2.4 Typography Standards

- **Font family:** Segoe UI (Power BI default, accessible, Windows-native)
- **Title size:** 16–20pt
- **Subtitle / section header:** 12–14pt
- **Data labels:** 9–11pt (never below 9pt)
- **Tooltip text:** 10–12pt
- **Avoid:** More than 2 font families in a single report
- **Avoid:** ALL CAPS for body text (use for KPI labels sparingly)

### 2.5 DAX & Data Model Standards

- **Measure naming:** PascalCase, descriptive (`TotalRevenue`, not `rev` or `total revenue`)
- **Column naming:** Title Case with spaces (`Product Category`, not `product_category`)
- **Avoid calculated columns** when a measure will suffice — calculated columns consume RAM
- **Use variables in DAX** for readability and performance:
  ```dax
  TotalRevenue =
  VAR _Revenue = SUMX(Sales, Sales[Quantity] * Sales[UnitPrice])
  RETURN
      IF(ISBLANK(_Revenue), 0, _Revenue)
  ```
- **Avoid IFERROR()** wrapping all measures — it masks model errors
- **Use DIVIDE()** instead of `/` to handle division by zero gracefully
- **Star schema preferred** over snowflake — fewer joins, better performance
- **Date table:** Always have a dedicated, contiguous Date dimension table
- **Relationships:** Single direction preferred; bidirectional only when justified and documented

### 2.6 Performance Standards

- **Visual count per page:** ≤10 visuals (each visual = a query to the model)
- **Slicer with >500 items:** Use search-enabled slicer or switch to dropdown
- **DirectQuery mode:** Avoid calculated columns and complex measures — push logic to source
- **Import mode:** Prefer for <1GB datasets; schedule refresh via Power BI Service
- **Row-level security (RLS):** Define at model level, never via page-level filters
- **Report-level filters:** Use instead of visual-level filters where possible (single query)

### 2.7 Accessibility Standards (Microsoft Accessibility Checker compliant)

- Every visual must have a **Title** (even if hidden — it is read by screen readers)
- **Alt text** on all images and non-data visuals
- **Tab order** set intentionally on every page
- **Focus mode** must work for all data visuals
- Avoid relying solely on color to convey meaning — use labels, patterns, or icons

### 2.8 Report-Level Best Practices

- **Consistent page naming:** Use descriptive names (`Executive Summary`, not `Page 1`)
- **Tooltip pages:** Use dedicated tooltip report pages instead of default tooltips for rich context
- **Bookmarks:** Use for navigation and toggle states, not for filtering (use slicers)
- **Drill-through pages:** Must have a back button and clear breadcrumb context
- **Report theme:** Always applied — never use default Office theme in production
- **Version control:** Use pbi-tools to extract PBIX to source-controllable TMDL/JSON

### 2.9 Narrative & Audience Standards

These rules govern the *content design* of a report — what story it tells and for whom. They apply at the report level and at the individual visual level.

- **One message per visual ("so what?" rule):** Every chart must have a single, clear takeaway. If a visual requires a paragraph of explanation to make sense, it is too complex — split it or simplify it. Ask: *what is the practical or statistical significance that warrants this visual's existence?*
- **Audience-centric design:** Deliver information relevant to the specific reader. Eliminate or reduce jargon for non-technical audiences. Tailor precision level (decimal places, terminology, complexity) to the audience's needs.
- **Contextualize the data:** Raw numbers are rarely sufficient. Show causality, mechanism, comparison, or structure to help the viewer understand the *significance* of the data, not just the value.
- **Stories have structure:** A well-designed report page has a narrative arc — context (what are we measuring?), finding (what does the data show?), and implication (what should the reader do or think?).
- **Avoid animations and transitions** that distract from data comprehension. Motion should serve interpretation, not aesthetics.

---

## 3. Evergreen Data Visualization Checklist (2024)

> **Source:** Stephanie Evergreen, *Data Visualization Checklist* (2024 edition), peer-reviewed with validity/reliability testing by Dr. Sena Sanjines. https://stephanieevergreen.com
>
> **How this is used in the project:**
> - The `CritiqueAgent` scores every visual and every page against these criteria
> - The `GeneratorAgent` uses these as generation constraints — visuals that would fail this checklist should not be produced
> - Scoring: **2** = fully met | **1** = partially met | **0** = not met | **n/a** = genuinely does not apply
> - Target score: **≥90%** of available points for a well-formatted visualization

---

### 3.1 TEXT
*Graphs contain little text — what exists must encapsulate the message clearly and concisely.*

| ID | Guideline | Detail | Max |
|---|---|---|---|
| T1 | **8–12 word descriptive title is a full sentence, left-justified, upper left** | Use a full takeaway sentence, not a generic phrase. Western audiences read upper-left first. Never centered. *Consolidated standard: Evergreen specifies 8–20 words; Berkeley BPMO specifies 6–12 words. We adopt 8–12 as the defensible overlap — long enough to be a meaningful sentence, short enough for rapid scanning.* | 2 |
| T2 | **Subtitle and/or annotations provide additional information** | Subtitles and in-graph annotations add explanatory power. Annotations must be *within* the graph, not in surrounding text. | 2 |
| T3 | **Text size is hierarchical and readable** | Title > Subtitle/Annotations > Labels > Source. Minimum 9pt for arm's-length reading; minimum 20pt for room-size display. | 2 |
| T4 | **Text is horizontal** | All text — titles, labels, axis titles — should be horizontal. Rotate the chart orientation if needed (e.g., column → bar) rather than rotating text. | 2 |
| T5 | **Data are labeled directly** | Remove the legend; place category labels directly near the data. Embedded legends increase cognitive load. | 2 |
| T6 | **Labels are used sparingly** | Avoid redundancy — do not show both data labels *and* a y-axis scale. Label every other year on a time axis if needed. Avoid axis titles; embed that context in the title instead. | 2 |

**TEXT subtotal: \_\_ / 12**

---

### 3.2 ARRANGEMENT
*Improper arrangement confuses or misleads. Thoughtful arrangement aids interpretation.*

| ID | Guideline | Detail | Max |
|---|---|---|---|
| A1 | **Proportions are accurate** | A ruler applied to the graph should match the proportional relationship in the data. Bar charts must start at 0. Non-zero baselines must be explicitly justified. | 2 |
| A2 | **Data are intentionally ordered** | Display data in logical order: frequency (greatest to least for nominal), time period (chronological), alphabetical, or meaningful groupings. Never default/arbitrary order. | 2 |
| A3 | **Axis intervals are equidistant** | Equal spacing between axis intervals, even if not every interval is labeled. Irregular data collection intervals should be noted with markers. | 2 |
| A4 | **Graph is two-dimensional** | No 3D effects, bevels, shadows, or perspective distortions of any kind. | 2 |
| A5 | **Display is free from decoration** | No clipart, stock illustrations, or purely decorative elements. Purposeful icons that aid interpretation are acceptable. | 2 |

**ARRANGEMENT subtotal: \_\_ / 10**

---

### 3.3 LINES
*Excessive lines — borders, tick marks, axes — add clutter. Remove them unless they aid interpretation.*

| ID | Guideline | Detail | Max |
|---|---|---|---|
| L1 | **Gridlines, if present, are muted** | Use faint gray gridlines on value axes only. If using data labels, remove value axis and gridlines entirely (full points). No gridlines on categorical axes. | 2 |
| L2 | **Graph does not have a border line** | The visual should blend into the surrounding canvas or slide. No bounding box. | 2 |
| L3 | **Axes do not have tick marks or axis lines** | Remove tick marks and axis lines whenever possible — they add noise without value. | 2 |
| L4 | **Graph has one horizontal and one vertical axis** | Avoid secondary y-axes. Use a connected scatter plot or two side-by-side charts instead. (A hidden secondary axis used purely to layer chart types is acceptable if viewers are not asked to interpret two y-scales.) | 2 |

**LINES subtotal: \_\_ / 8**

---

### 3.4 COLOR
*Color is a preattentive attribute — viewers notice it immediately. Use it purposefully.*

| ID | Guideline | Detail | Max |
|---|---|---|---|
| C1 | **Color scheme is intentional** | Never use software default colors. Use the organization's brand colors or the defined report theme. | 2 |
| C2 | **Color is used to highlight key patterns** | Use a single action color to direct attention to the key insight. Supporting/comparison data should be a muted neutral (gray preferred). | 2 |
| C3 | **Color is legible when printed in black and white** | Viewer should still distinguish data series and draw correct conclusions from a grayscale print. | 2 |
| C4 | **Color is legible for people with colorblindness** | Avoid red-green and yellow-blue combinations. Never use red=bad and green=good as the sole differentiator. (~8% of males affected by red-green deficiency.) | 2 |
| C5 | **Text sufficiently contrasts background** | Dark text on light background (or vice versa). Minimum 4.5:1 contrast ratio (WCAG AA). Use a color contrast checker. | 2 |

**COLOR subtotal: \_\_ / 10**

---

### 3.5 OVERALL
*Only visualize data that needs attention. Unnecessary graphics dilute the power of the important ones.*

| ID | Guideline | Detail | Max |
|---|---|---|---|
| O1 | **Graph highlights a significant finding or conclusion** | Each visual should have an evident, meaningful story for its intended audience. Comparison context helps viewers understand the significance. | 2 |
| O2 | **The type of graph is appropriate for the data** | Match chart type to the data relationship: trends → line/area/slope/waterfall; part-to-whole → donut/treemap; comparison → bar/column; correlation → scatter. | 2 |
| O3 | **Graph has appropriate level of precision** | Use the level of decimal precision your audience needs. Most public-facing charts need no decimal places. Avoid p-values in non-academic contexts. | 2 |

**OVERALL subtotal: \_\_ / 6**

---

### 3.6 Evergreen Checklist — Machine-Readable Schema

The `CritiqueAgent` emits this structure for Evergreen scoring alongside the existing 7-dimension Power BI rubric:

```json
{
  "evergreen_checklist": {
    "text": {
      "T1_descriptive_title": { "score": 0, "note": "" },
      "T2_subtitle_annotations": { "score": 0, "note": "" },
      "T3_text_hierarchy": { "score": 0, "note": "" },
      "T4_horizontal_text": { "score": 0, "note": "" },
      "T5_direct_labels": { "score": 0, "note": "" },
      "T6_labels_sparse": { "score": 0, "note": "" }
    },
    "arrangement": {
      "A1_accurate_proportions": { "score": 0, "note": "" },
      "A2_intentional_order": { "score": 0, "note": "" },
      "A3_equidistant_intervals": { "score": 0, "note": "" },
      "A4_two_dimensional": { "score": 0, "note": "" },
      "A5_no_decoration": { "score": 0, "note": "" }
    },
    "lines": {
      "L1_muted_gridlines": { "score": 0, "note": "" },
      "L2_no_border": { "score": 0, "note": "" },
      "L3_no_tick_marks": { "score": 0, "note": "" },
      "L4_single_axis": { "score": 0, "note": "" }
    },
    "color": {
      "C1_intentional_color": { "score": 0, "note": "" },
      "C2_highlight_pattern": { "score": 0, "note": "" },
      "C3_bw_legible": { "score": 0, "note": "" },
      "C4_colorblind_safe": { "score": 0, "note": "" },
      "C5_text_contrast": { "score": 0, "note": "" }
    },
    "overall": {
      "O1_highlights_finding": { "score": 0, "note": "" },
      "O2_appropriate_chart_type": { "score": 0, "note": "" },
      "O3_appropriate_precision": { "score": 0, "note": "" }
    },
    "total_points": 0,
    "max_points": 0,
    "percentage": 0.0,
    "na_items": []
  }
}
```

**Percentage bands:**
- **90–100%** — Well-formatted. Publish with confidence.
- **75–89%** — Good. Address flagged items before sharing widely.
- **50–74%** — Needs work. Multiple issues likely confusing viewers.
- **< 50%** — Major rework required. Do not publish.

---

### 3.7 Cross-Reference: Evergreen ↔ Power BI Standards

Where Evergreen criteria map directly to Power BI-specific standards in Section 2:

| Evergreen ID | Evergreen Guideline | Section 2 Cross-Reference |
|---|---|---|
| T1 | Descriptive title, 8–12 words *(consolidated)* | §2.4 Typography — title size; §2.9 Narrative — "so what?" rule |
| T3 | Text size hierarchical, min 9pt | §2.4 Typography — 9pt minimum, size hierarchy |
| T4 | Horizontal text | §2.4 Typography — Segoe UI, label sizing |
| A2 | Intentional data ordering | §2.3 Layout — spatial flow priority |
| A4 | Two-dimensional only | §2.1 Visual Selection — "Avoid 3D charts (always)" |
| A5 | No decoration | §2.3 Layout — white space principle |
| C1 | Intentional color scheme | §2.2 Color — "Never use default theme in production" |
| C2 | Color highlights key patterns | §2.2 Color — action color, muted supporting data |
| C4 | Colorblind-safe | §2.2 Color — "Never use red/green as only differentiator" |
| C5 | Text contrast ≥4.5:1 | §2.2 Color — "Minimum 4.5:1 (WCAG AA)" |
| L4 | Single y-axis | §2.1 Visual Selection — Chart type guidance |
| O1 | Highlights a finding | §2.9 Narrative — "one message per visual / so what?" |
| O2 | Appropriate chart type | §2.1 Visual Selection — Full chart selection table |
| O3 | Appropriate precision | §2.9 Narrative — audience-centric precision |

**⚠️ Conflict resolution — Title word count:**
Evergreen T1 specifies 8–20 words; Berkeley BPMO specifies 6–12 words. These documents were authored independently for different contexts. We adopt **8–12 words** as the consolidated standard — the intersection of both ranges, producing titles that are descriptive enough to convey a finding but short enough for rapid scanning.

> **Note on conflicts (general):** Where any two source frameworks diverge, apply the **more restrictive** rule unless the conflict is documented here with an explicit resolution. Both source sets are evidence-based.

### 3.8 Checklist Sources & Attribution

| Framework | Author / Organisation | Year | URL |
|---|---|---|---|
| Data Visualization Checklist | Stephanie Evergreen (with Ann K. Emery; validity testing by Dr. Sena Sanjines) | 2024 | https://stephanieevergreen.com |
| Data Visualization Checklist | UC Berkeley BPMO Data Intelligence Team | 2020 | https://bpm.berkeley.edu |

---

## 4. Default Report Theme
<!-- was Section 3 -->

> **⚠️ ACTION REQUIRED:** Replace the placeholder below with your actual theme JSON.
> Place your theme file at: `themes/default-theme.json`
> The theme is auto-applied to all generated reports.

```json
{
  "name": "DefaultTheme",
  "dataColors": [
    "#118DFF",
    "#12239E",
    "#E66C37",
    "#6B007B",
    "#E044A7",
    "#744EC2",
    "#D9B300",
    "#D64550"
  ],
  "background": "#F5F5F5",
  "foreground": "#252423",
  "tableAccent": "#118DFF",
  "visualStyles": {
    "*": {
      "*": {
        "fontFamily": [{ "value": "Segoe UI" }],
        "fontSize": [{ "value": 10 }]
      }
    }
  }
}
```

> **To update:** Replace contents of `themes/default-theme.json` and run `python backend/utils/theme_validator.py` to validate.

---

## 5. Critique Scoring Rubric

> The critique system uses **two complementary scoring frameworks**:
> 1. **Power BI Dimension Scores** (Section 2) — 1–5 scale across 9 specialized dimensions.
> 2. **Evergreen Checklist Score** (Section 3) — 0/1/2 per criterion, reported as a percentage.
>
> Both scores are always reported. The Evergreen percentage is the primary headline metric for communicating quality to non-technical stakeholders.

When critiquing a PBIX, the **Orchestrator** coordinates 9 specialists. Each specialist scores their assigned dimensions 1–5 and provides prioritized recommendations with a `confidence` score.

```json
{
  "report_name": "",
  "critique_version": "2.0",
  "overall_score": 0,
  "evergreen_percentage": 0.0,
  "evergreen_band": "Needs work",
  "dimensions": {
    "visual_selection": { "score": 0, "findings": [], "recommendations": [] },
    "color_design": { "score": 0, "findings": [], "recommendations": [] },
    "layout_composition": { "score": 0, "findings": [], "recommendations": [] },
    "typography": { "score": 0, "findings": [], "recommendations": [] },
    "dax_data_model": { "score": 0, "findings": [], "recommendations": [] },
    "performance": { "score": 0, "findings": [], "recommendations": [] },
    "accessibility": { "score": 0, "findings": [], "recommendations": [] },
    "governance_security": { "score": 0, "findings": [], "recommendations": [] },
    "audience_ux": { "score": 0, "findings": [], "recommendations": [] }
  },
  "evergreen_checklist": { "...": "see Section 3.6 schema" },
  "critical_issues": [],
  "quick_wins": [],
  "specialist_reports": {}
}
```

**Scoring guide:**
- **5** — Exceeds standard, exemplary practice
- **4** — Meets standard with minor improvements possible
- **3** — Partially meets standard, notable gaps
- **2** — Below standard, significant issues present
- **1** — Does not meet standard, major rework needed

---

## 6. Agent Roles & Responsibilities

### 6.1 GeneratorAgent
- **Input:** Natural language prompt, image, CSV/Excel schema, or existing PBIX
- **Output:** PBIX layout JSON + data model definition
- **Workflow:** Implements a **Two-Pass Generation** strategy:
    1.  **Skeleton Pass:** Selects a "Gold Standard" layout template (e.g., DHL Executive) based on the intent.
    2.  **Population Pass:** Maps specific visuals and fields into the pre-validated "slots" of the skeleton.
- **Rules:** Must apply default theme; must follow visual selection guidelines (§2.1); must use `LayoutTilingAgent` for deterministic alignment.

---

## 7. Layout Templates & Scaffolding
To ensure "Gold Standard" quality, the system uses a registry of pre-validated skeletons:
- **DHL Executive Template:** 16px margins, 120px Hero Row (Top), 60px Insight Bar, 2-column Main Content.
- **Deep-Dive Analyst Template:** Focused on high-density matrices and slicer panels.
- **Mobile-Optimized Template:** Single-column vertical flow for Power BI Mobile.

### 6.2 OrchestratorAgent & Specialist Panel
The orchestrator manages a panel of **9 specialists** running in parallel for critiques.

### 6.3 Generative V2 Agents
To improve quality beyond simple wireframes, the following specialized generative agents are available:

1.  **DAX Generator Agent** — Generates performant, variable-based DAX measures.
2.  **M Architect Agent** — Generates Power Query (M) scripts to bridge the semantic gap.
3.  **Layout Tiling Agent** — Optimizes visual coordinates (x, y, w, h) for alignment and F-pattern reading. Accepts `template_key` param — do not hardcode `DHL_EXECUTIVE`.
4.  **IntentClassifierAgent** — Converts raw user prompt into a typed `GenerationBrief` (domain, audience, KPIs, `template_key`, `enriched_prompt`). Replaces the old free-text `_plan_report_narrative()`.
5.  **TemplateSelectionAgent** — Keyword fast-path + LLM fallback; returns `TemplateSelection.template_key`. Sync `select()` for known contexts, async `select_async()` for ambiguous prompts.
6.  **TitleEngineerAgent** — Batch-rewrites all visual titles to Evergreen T1 sentences (8–12 words). One LLM call per generation, runs after layout tiling.
7.  **ContrastAuditAgent** — Zero-LLM WCAG AA 4.5:1 contrast check. Always warnings-only, never blocks assembly.
8.  **DataValidatorAgent** — Pre-generation CSV/Excel quality check (missing headers, high cardinality, empty columns). Zero-LLM, runs before draft LLM call.

---

## 7. File Structure Reference
- **Input:** Existing PBIX + modification instructions (NL or structured)
- **Output:** Modified PBIX
- **LLM:** Gemini (for instruction parsing) + Claude (for validation)
- **Rules:** Must preserve existing data model unless explicitly told to change it; must not remove RLS rules; must backup original before modification

### 6.4 ExportAgent
- **Input:** In-memory report definition
- **Output:** .pbix file written to `outputs/`
- **LLM:** None (deterministic)
- **Rules:** Must validate file integrity post-export; must apply theme before export

---

## 7. Hybrid Intelligence & Deterministic Logic
The project supports a **Local-First** operational model:
- **`LLM_MODE` Toggle:** Switch between `cloud` (Gemini/Claude) and `local-only` in `.env`.
  `local-only` routes to `llamacpp` if a GGUF model file exists at `LLAMACPP_MODEL_PATH`, otherwise falls back to Ollama.
- **`LLM_PROVIDER=llamacpp`:** Runs Qwen2.5-3B (or Phi-3/Mistral) entirely in-process — no server, no internet after first download. Use `python scripts/download_model.py` to fetch the model.
- **Deterministic Auditing:** 80% of design critiques are math-based (Evergreen T1, A1, C5) and run without any API call.
- **Tiling Engine Fallback:** The `LayoutTilingAgent` uses a geometric tiling engine (`apply_hero_row_tiling`) if the LLM is unavailable or slot count overflows the template.
- **ContrastAuditAgent:** Pure WCAG math — never calls an LLM regardless of provider setting.

---

## 8. File Structure Reference

```
powerbi-agent/
├── AGENT.md                    ← This file (AI context & standards)
├── ROADMAP.md                  ← Project roadmap
├── CONTRIBUTING.md             ← Pitfall patterns for future agents
├── README.md                   ← Setup & usage
├── .env.example                ← Environment variable template
├── backend/
│   ├── api/                    ← FastAPI route handlers
│   ├── agents/                 ← All agents (generator, orchestrator, specialists)
│   │   ├── generator_agent.py  ← Core pipeline — read §9 before editing
│   │   ├── intent_classifier_agent.py  ← Step 1 of generate_from_text
│   │   ├── template_selection_agent.py ← Selects layout template
│   │   ├── title_engineer_agent.py     ← Evergreen T1 title rewrites
│   │   ├── contrast_audit_agent.py     ← WCAG AA check (zero LLM)
│   │   └── data_validator_agent.py     ← Pre-gen data quality check
│   ├── services/
│   │   ├── llm_service.py      ← Unified LLM router (gemini/claude/ollama/llamacpp)
│   │   ├── pbix_service.py     ← PBIX assembly and spec parsing
│   │   ├── theme_service.py    ← load_theme() used by ContrastAuditAgent
│   │   └── geometry_service.py ← GeometryTool overlap detection + tiling
│   ├── core/                   ← config, exceptions, logging, validation
│   └── models/schemas.py       ← All Pydantic models (VisualType literals live here)
├── frontend/                   ← React + Vite UI
├── models/                     ← GGUF model files (gitignored, download via script)
│   └── qwen2.5-3b-instruct-q4_k_m.gguf  ← Default in-process LLM
├── scripts/
│   ├── download_model.py       ← Download GGUF model (qwen2.5-3b / phi3 / mistral)
│   ├── test_llamacpp.py        ← Smoke test for llamacpp provider
│   └── soak_test.py            ← Sustained load test (health + generate + admin)
├── themes/
│   └── default-theme.json      ← ⚠️ Replace with your brand theme
├── uploads/                    ← Temporary input file storage
├── outputs/                    ← Generated PBIX + spec JSON exports
└── tests/
```

---

## 8. Key Technical Constraints

- PBIX files are ZIP archives — manipulate with Python `zipfile` module
- The `Layout` file inside PBIX is JSON (no extension) — this is where visuals live
- The `DataModel` is a binary Analysis Services database — use `pbi-tools` or Tabular Editor for manipulation
- Power BI Desktop must be installed on Windows for full PBIX open/refresh validation
- `pbi-tools` CLI must be on system PATH for DataModel extraction/compilation
- Never commit `.pbix` files to git — extract to source via pbi-tools first

---

## 9. Generator Architecture: Truth vs. Documentation

> **Updated:** 2026-04-04 following a full codebase audit. Any agent editing `generator_agent.py` MUST read this section.

### 9.1 The Actual Generation Pipeline (as implemented, Phase 9 final)

> **Updated:** 2026-04-04 (Phase 9 wiring). All 5 new specialist agents are now active.

```
generate_from_text():
  1. intent_classifier.classify(prompt, page_count)
         → GenerationBrief { domain, audience, required_kpis, template_key, enriched_prompt }
  2. llm_json(GENERATOR_SYSTEM_PROMPT, enriched_prompt)
         → full ReportSpec draft
  3. orchestrator.critique(mock_report)
         → 9 LLM specialists in parallel; produces CritiqueResult
  4. if overall_score < 4.0: llm_json(MODIFIER_SYSTEM_PROMPT)
         → refined ReportSpec
  5. _run_phase7_and_build(spec, template_key=brief.template_key):
       5a. layout_tiler.optimize_layout(spec, template_key)
               → template-aware slot mapping (DHL_EXECUTIVE / DEEP_DIVE_ANALYST / MOBILE_OPTIMIZED)
               → GeometryTool F-pattern validation; LLM fallback if slots overflow
       5b. title_engineer.rewrite_titles(spec)
               → all visual titles rewritten to Evergreen T1 sentences (8–12 words)
       5c. dax_generator.generate_measures(spec)
               → DAX measures; returns DAXGeneratorResponse (access .measures, NOT len())
       5d. narrative_specialist.generate_executive_summary()
               → insight bar text for each page
       5e. doc_agent.generate_dictionary(spec, measures)
               → data dictionary; writes to outputs/
  6. _build_response_from_spec(spec):
       6a. GeometryTool.detect_overlaps() + apply_hero_row_tiling() if needed
       6b. validate_report_spec(spec) → initial warnings list
       6c. contrast_auditor.audit(spec, load_theme(spec.theme_path))
               → WCAG AA 4.5:1 contrast check; warnings appended (NEVER blocks)
       6d. quality_gate.review(spec) → QA issues appended as warnings
       6e. assemble_pbix(spec, output_dir) → writes .pbix file
       6f. spec.model_dump_json() persisted to outputs/{name}_spec_{ts}.json
```

**generate_from_data_file() additions (Phase 9):**
- After `_summarise_data_file()`: `data_validator.validate(schema_info, filename)` → data quality warnings merged into response.
- `template_selector.select_async(f"Data report from {filename}")` → `template_key` passed to Phase 7.

**generate_from_image() additions (Phase 9):**
- `template_selector.select("[image recreation]")` → `template_key` passed to Phase 7.

**Key design note:** The LLM generates a full spec first; the template is applied *afterward* in step 5a. This means the tiler may need to re-layout if the LLM chose different visual counts than the template expects — this is by design (LLM provides intent, template enforces alignment).

### 9.2 Generation Path Parity Matrix (Phase 9 final — all paths complete)

All four input paths call the same Phase 7 optimization chain via `_run_phase7_and_build()`:

| Step | `generate_from_text` | `generate_from_image` | `generate_from_data_file` | `generate_from_pbix` |
|---|---|---|---|---|
| Intent classification | ✅ IntentClassifierAgent | ❌ (image has no text prompt) | ❌ (schema-driven) | ❌ (spec-driven) |
| Data quality check | ❌ | ❌ | ✅ DataValidatorAgent | ❌ |
| Template selection | ✅ via brief.template_key | ✅ select() sync | ✅ select_async() | ❌ default DHL_EXECUTIVE |
| Specialist review | ✅ `_refine_if_needed` | ✅ `_refine_if_needed` | ✅ `_refine_if_needed` | ✅ `_refine_if_needed` |
| Layout tiling (template-aware) | ✅ | ✅ | ✅ | ✅ |
| Title rewriting (T1 Evergreen) | ✅ TitleEngineerAgent | ✅ | ✅ | ✅ |
| DAX generation | ✅ | ✅ | ✅ | ✅ |
| Narrative populate | ✅ | ✅ | ✅ | ✅ |
| Contrast audit | ✅ ContrastAuditAgent | ✅ | ✅ | ✅ |
| Quality gate | ✅ | ✅ | ✅ | ✅ |

### 9.3 Known Bugs Resolved in Phase 9

| Bug | Location | Root Cause | Fix Applied |
|---|---|---|---|
| `INSIGHT_BAR` never fills | `templates.py:34` | `types=["textbox","shape"]` — neither is a valid `VisualType` | Changed to `["card","multiRowCard"]` |
| 2 critique dimensions dropped | `orchestrator_agent.py:_merge_results` | `governance_security` and `audience_ux` not in `dimension_scores` dict | Added both missing keys |
| Dynamic theme silently lost | `generator_agent.py:315` | `spec.theme_name` assigned — field doesn't exist on `ReportSpec` | Changed to `spec.theme_path` |
| LLM layout fallback unreachable | `layout_tiling_agent.py:58–84` | Dead code outside method body (structural indentation bug) | Moved into `optimize_layout` properly |
| QA gate never fires | `generator_agent.py:62` | `self.quality_gate` instantiated but never called | Added call in `_build_response_from_spec` |
| Evergreen score always 0% | `orchestrator_agent.py:_merge_results` | Fields exist on model but calculation never implemented | Added scoring from AGENT.md §3 criteria |
| `generate_from_data_file` wireframe-only | `generator_agent.py:332–351` | Returns after `parse_report_spec` with no Phase 7 | Added full Phase 7 chain |
| `generate_from_pbix` wireframe-only | `generator_agent.py:353–381` | Same as above | Added full Phase 7 chain |
| Duplicate refine logic | `generator_agent.py:127–150` | Inline loop duplicates `_refine_if_needed` | Consolidated to single helper |

### 9.4 Template Slot Type Contract

Every `LayoutSlot.types` list MUST contain only values from `VisualType` (or `"any"` as a wildcard). Never use `"textbox"`, `"shape"`, or other Power BI internal object names as slot types — the template mapper will silently fail to fill those slots.

---

## 10. Environment Variables

```env
# ── LLM Provider ──────────────────────────────────────────────────────────────
# Options: gemini | anthropic | ollama | llamacpp
LLM_PROVIDER=llamacpp

# local-only: routes to llamacpp if GGUF found, else Ollama. No cloud calls.
# cloud: uses LLM_PROVIDER above (gemini/anthropic)
LLM_MODE=local-only

# ── Cloud Keys (only needed when LLM_PROVIDER != llamacpp) ───────────────────
ANTHROPIC_API_KEY=your_key_here
GOOGLE_API_KEY=your_key_here

# ── Ollama (only needed when LLM_PROVIDER=ollama) ────────────────────────────
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3

# ── llama-cpp-python (self-contained, no server, no internet after download) ──
# Download model first:  python scripts/download_model.py
# Options: qwen2.5-3b (2GB, best JSON), phi3 (2.3GB), mistral (4.1GB, best quality)
LLAMACPP_MODEL_PATH=models/qwen2.5-3b-instruct-q4_k_m.gguf
LLAMACPP_N_CTX=4096        # context window — increase to 8192 for long prompts
LLAMACPP_N_THREADS=0       # 0 = auto-detect from cpu_count()
LLAMACPP_N_GPU_LAYERS=0    # 0 = CPU only; increase for Metal/CUDA offload
LLAMACPP_VERBOSE=false     # true = show llama.cpp token output (debug only)
```

---

## 11. Architecture Decision Log

| Decision | Rationale | Date |
|---|---|---|
| Template mapper runs *after* LLM draft (not before) | Simpler to implement; LLM draft provides visual intent, template enforces alignment. Accepted trade-off: occasional mismatches require a second LLM call for re-layout. | Phase 7 |
| `QualityGateAgent` is a separate class not merged into `_build_response_from_spec` | Separation of concerns — quality review is LLM-assisted and async; assembly is deterministic. Keeping them separate allows fast mode to skip QA without touching assembly logic. | Phase 9 |
| `evergreen_percentage` calculated in Orchestrator not in specialists | Evergreen criteria span multiple specialist domains (text = narrative, color = design, layout = composition). Only the Orchestrator has the full merged picture needed for an accurate total score. | Phase 9 |
| Two layout templates added (Deep-Dive Analyst, Mobile) alongside DHL Executive | Different report intents require different visual density and flow. One template can't serve a CFO executive summary and a drill-down analyst view simultaneously. | Phase 9 |
| `IntentClassifierAgent` replaces `_plan_report_narrative()` | The old helper returned an unstructured text string. The new agent returns a typed `GenerationBrief` with `template_key`, `enriched_prompt`, `domain`, `audience`, and `required_kpis`. Structured output avoids prompt injection via user-controlled narrative and enables downstream agents to consume individual fields. `_plan_report_narrative()` kept in file for debugging but no longer called. | Phase 9 wiring |
| `ContrastAuditAgent` is pure-deterministic, zero LLM | WCAG AA contrast ratios are a mathematical formula (WCAG 2.1 relative luminance). Using an LLM for a deterministic check adds latency and cost with no quality benefit. Result is always warnings-only; it never blocks assembly. | Phase 9 wiring |
| `DataValidatorAgent` runs before LLM draft, not after | Pre-generation validation catches schema issues (empty columns, high cardinality, missing headers) before they corrupt the spec. Running after assembly is too late — the LLM has already made poor visual-type decisions based on bad schema data. | Phase 9 wiring |
| `TemplateSelectionAgent` has a sync fast-path (`select()`) and async LLM fallback (`select_async()`) | The sync keyword classifier is sufficient for 90% of cases and adds zero latency. The async LLM fallback handles ambiguous prompts. Callers choose the appropriate method based on whether they're already in an async context. | Phase 9 wiring |
| `llamacpp` provider falls back to `ollama` in local-only mode | If no GGUF is found at `LLAMACPP_MODEL_PATH`, `LLM_MODE=local-only` silently falls back to Ollama rather than crashing startup. This lets the app work during model download and for users who prefer Ollama. | Phase 10 |
| llama-cpp-python serialised via `asyncio.Lock` not `Semaphore(1)` | `llama_cpp.Llama` is not thread-safe — two concurrent `asyncio.to_thread()` calls would cause undefined behaviour. A `Lock` makes the serialisation explicit and self-documenting. A `Semaphore(1)` would work but hides intent. | Phase 10 |
| `_get_llamacpp_llm()` is a lazy singleton loaded on first call | Loading a 2–4 GB GGUF model at import time would slow every test and startup that doesn't use llamacpp. Lazy load means zero cost until the first actual inference call. | Phase 10 |
| Phase 7 `_populate_narrative` + `doc_agent` run with `asyncio.gather` | Both agents need only the DAX measures output — they have no data dependency on each other. Running them in parallel saves one full LLM call latency (~15–40s on Ollama, ~2–4s on cloud). | Phase 10 |


---

## 12. LLM Provider Quick-Reference

| Provider | `LLM_PROVIDER=` | Requires | JSON quality | Speed (x86_64 CPU) | Notes |
|---|---|---|---|---|---|
| Gemini 2.0 Flash | `gemini` | `GOOGLE_API_KEY` | ⭐⭐⭐⭐⭐ | ~1–3s/call | Best quality. Supports vision. |
| Claude 3.5 Sonnet | `anthropic` | `ANTHROPIC_API_KEY` | ⭐⭐⭐⭐⭐ | ~2–5s/call | Best for critique/modify. |
| llama-cpp-python | `llamacpp` | GGUF model file | ⭐⭐⭐⭐ | ~60–180s/call | **Self-contained, no API key.** Install: `pip install llama-cpp-python` + `python scripts/download_model.py` |
| Ollama | `ollama` | Ollama server running | ⭐⭐⭐ | ~30–120s/call | Requires separate process. |

### llamacpp structured output — how it works

`LlamaGrammar.from_json_schema()` converts a Pydantic model's JSON schema into a GBNF grammar that constrains token generation. The model **cannot** produce output that violates the schema. This is superior to post-hoc JSON parsing or instructor retries.

```python
# _llamacpp_call_sync internals — do not replicate this pattern elsewhere
schema = response_model.model_json_schema()
grammar = LlamaGrammar.from_json_schema(json.dumps(schema))
result  = llm.create_chat_completion(messages=messages, grammar=grammar)
return   response_model.model_validate_json(result["choices"][0]["message"]["content"])
```

### instructor.from_llama_cpp() does NOT exist in instructor 1.x

`instructor` 1.14.x only exposes `from_litellm`, `from_openai`, `from_perplexity`, `from_provider`. Any code using `instructor.from_llama_cpp()` will fail with `AttributeError`. Use `LlamaGrammar` instead (see above).

---

## 13. Soak Test Findings (Phase 10)

Run: `python scripts/soak_test.py [duration_s] [generate_workers] [mixed|gen|crit]`

> **Important:** The soak script defaults to `http://127.0.0.1:8000/api/v1`. If the backend is running on a different port (e.g., 8001), always pass `SOAK_BASE_URL`:
> ```bash
> SOAK_BASE_URL="http://127.0.0.1:8001/api/v1" python scripts/soak_test.py 60 1 mixed
> ```
> The health check URL is now derived automatically from `SOAK_BASE_URL` — no separate override needed (fixed 2026-04-05).

### Results — 90s, 2 workers, local Ollama (llama3:8b)

| Endpoint | Requests | Error rate | p50 | p95 | p99 |
|---|---|---|---|---|---|
| `GET /health` | 850 | 0% | 3ms | 5ms | 13ms |
| `GET /admin/config` | 18 | 0% | 3ms | 6ms | 6ms |
| `POST /generate/text` | 2 | 100% (ReadTimeout) | — | — | — |
| Memory (RSS delta) | — | — | +0.0 MB | — | **No leak** |

### Results — 60s, 1 worker, cloud backend (port 8001)

| Endpoint | Requests | Success | p50 | p95 | Notes |
|---|---|---|---|---|---|
| `GET /health` | 580 | ✅ 100% | 2ms | 8ms | Rock-solid |
| `GET /admin/config` | 12 | ✅ 100% | 20ms | 21ms | Rock-solid |
| `POST /generate/text` | 54,277 | ❌ 0% | 1ms | 1ms | All 429 (rate limiter firing correctly) |
| Memory (RSS delta) | — | ✅ stable | Δ+0.0 MB | — | No leak |

**Generate 429 explanation:** The soak worker fires `POST /generate/text` in a tight loop at ~895 req/s, which immediately saturates the per-IP rate limiter. This is **correct behaviour** — the rate limiter is doing its job. The soak test validates infrastructure resilience, not LLM throughput.

**Generate 500 explanation (first ~100 requests before rate limiting kicks in):** The generate endpoint returns 500 when called with a minimal soak payload if no LLM is reachable (e.g., Ollama not running, API key misconfigured). These are application-level errors, not infrastructure failures.

### Root cause of generate timeout

The full Phase 10 pipeline makes **≥10 serial LLM calls** per report:

```
IntentClassifier(1) → Draft(1) → 9 Specialists(parallel) → Refine?(1) →
TitleEngineer(1) → DAX(1) → Narrative+Doc(parallel, saves 1 call) → QualityGate(1)
```

On `llama3:8b` via Ollama (~30–120s/call), total wall time is **3–7 minutes**. The 120s soak client timeout was too short. Raised to 600s default.

**With cloud LLM (Gemini/Claude):** ~1–3s/call → total ~30–60s per report ✅
**With llamacpp Qwen2.5-3B (CPU):** ~60–180s/call → total ~10–30 minutes (acceptable for batch use)

### Key insight: infrastructure is rock-solid

The timeout is purely a model latency issue, not a bug. Health endpoint and all sync paths are stable. No memory leaks observed.

---

## 14. Local Development Environment Notes

### Actual running ports (may differ from README defaults)

| Service | README default | Actual port in use | Verify |
|---|---|---|---|
| Backend (FastAPI/uvicorn) | 8000 | **8001** | `curl http://localhost:8001/health` |
| Frontend (Vite) | 5173 | **5173** | `curl -s http://localhost:5173 \| grep '<title>'` |

> **Why 8001?** The backend was started with `--port 8001`. The README says 8000 but the actual process binds 8001. Always verify with `lsof -iTCP -sTCP:LISTEN -n -P | grep uvicorn` before assuming a port.

### ⚠️ Port 3001 is occupied by a different project

Port 3001 on this machine runs **FPL DNA** (`/Users/iDavid/Documents/FPL codes/fpl-website/frontend`) — a completely separate Next.js application. Do **not** confuse it with this project's frontend. Always confirm with `curl -s http://localhost:PORT | grep '<title>'`.

### venv is Windows-style (cannot be activated on macOS)

The `venv/` directory was created on Windows. It has a `Scripts/` folder instead of `bin/`, so the standard `source venv/bin/activate` fails on macOS/Linux.

**Workaround:** Use the system `python3` directly (Python 3.12 at `/Library/Frameworks/Python.framework/Versions/3.12/`). All required packages (`uvicorn`, `fastapi`, `pydantic`, etc.) are installed at the system level.

```bash
# ✅ Works on macOS
python3 -m uvicorn backend.api.main:app --reload --port 8001

# ❌ Fails on macOS (Windows venv layout)
source venv/bin/activate
```

> **Note:** The system Python 3.12 packages were built for arm64. Do not attempt to run the arm64 pydantic-core with an x86_64 Python — you will get a `dlopen` architecture mismatch error.

### Starting the stack from scratch

```bash
# Terminal 1 — Backend
cd /Users/iDavid/Documents/powerbi-agent
python3 -m uvicorn backend.api.main:app --reload --port 8001

# Terminal 2 — Frontend
cd /Users/iDavid/Documents/powerbi-agent/frontend
npm run dev          # starts Vite on http://localhost:5173
```

Verify both are the correct app before working:
```bash
curl http://localhost:8001/health          # → {"status":"healthy",...}
curl -s http://localhost:5173 | grep title # → <title>PBI Visual Agent</title>
```
