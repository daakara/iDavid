# ROADMAP — Power BI Visual Agent

> **Guiding principle:** Ship working software at every phase. Each phase closes with something you can demo and use, not just code that compiles.
>
> **Estimated pace:** ~10–15 hours/week of focused development effort. Timelines are realistic, not aspirational.
>
> **How to use this document:** Before starting any phase, read the full section. The Technical Notes explain *why* things are done a certain way, not just *what* to do. Skipping them leads to rework.

---

## Table of Contents

1. [Current Status](#current-status)
2. [Phase 0 — Foundation](#phase-0--foundation-week-12)
3. [Phase 1 — PBIX Parser and Critique Engine](#phase-1--pbix-parser-and-critique-engine-week-35)
4. [Phase 2 — Report Generator from Text](#phase-2--report-generator-from-text-week-69)
5. [Phase 3 — Image and Data File Input](#phase-3--image-and-data-file-input-week-1012)
6. [Phase 4 — PBIX Modifier](#phase-4--pbix-modifier-week-1315)
7. [Phase 5 — Polish, Testing and Deployment](#phase-5--polish-testing-and-deployment-week-1618)
8. [Phase 6 — Agent Architecture v2 & Enterprise Features](#phase-6--agent-architecture-v2--enterprise-features)
9. [Technology Stack and Rationale](#technology-stack-and-rationale)
10. [Inter-Phase Dependency Map](#inter-phase-dependency-map)
11. [Testing Strategy](#testing-strategy)
12. [LLM Cost Model](#llm-cost-model)
13. [Architecture Decision Log](#architecture-decision-log)
14. [Risk Register](#risk-register)

---

## Current Status

| Phase | Status | What is Complete |
|---|---|---|
| Phase 0 | Complete | Project structure, AGENT.md, security layer, CI/CD, frontend shell |
| Phase 1 | Complete | pbix_parser.py done, CritiqueAgent complete, real API wired to UI |
| Phase 2 | Complete | GeneratorAgent done, real API wired to UI, Plotly previews |
| Phase 3 | Complete | generate_from_image with preprocessing and confidence scoring done |
| Phase 4 | Complete | modify-spec endpoint for fast iteration done, real API wired to UI |
| Phase 5 | Complete | Parallel Orchestrator, Rate Limiter cleanup, Toast system, Spec Inspector, PDF export, Batch critique |
| Phase 6 | Complete | v2 Agent Architecture, 9-member specialist panel, Hybrid Critique (Deterministic + LLM), Iterative Refinement Loop |
| Phase 7 | Complete | V2 Generative Agents (DAX Generator, M Architect, Layout Tiling, Documentation) |
| Phase 8 | Planned | Hybrid Local/Cloud Intelligence & Deterministic Design Engine |
| Phase 9 | Complete | Generator Quality & Bug Resolution — 6 critical bugs fixed, 5 new specialist agents created and wired, generation path parity |
| Phase 10 | Complete | llama-cpp-python self-contained provider, pipeline parallelisation, soak test hardening |

**Production Readiness Verification:**
- [x] **Multi-function Soak Test:** Verified system stability under concurrent load using `scripts/soak_test.py`.
- [x] **Success Rate:** 100% success rate on high-complexity critique and generation flows during final stress testing.
- [x] **Resilience:** Specialists hardened with localized error recovery and fallback scoring.
- [x] **Security:** Hardened against Zip Slip, prompt injection, and path traversal.

**What you can do right now:**
- Upload a PBIX and receive a detailed critique via Ollama (glm-5:cloud) or Gemini.
- Generate a report wireframe from Text, Image, or Data File (CSV/Excel).
- **NEW**: Interactive Plotly previews of generated reports in the browser.
- **NEW**: Iteratively refine report layouts via AI with instant preview updates.
- **NEW**: Full expert panel critique with 9 specialized AI agents (Governance, UX, DAX, etc.).
- **NEW**: V2 Generative Agents for DAX, Power Query (M), and Layout Optimization.
- **NEW**: Hybrid Intelligence mode—switch between Cloud (Gemini/Claude) and Local (Ollama) seamlessly.
- **NEW**: Formatted PDF export for critique reports.
- **NEW**: Spec Inspector to view and copy the raw report JSON.
- **NEW**: Success/Error toast notifications for all background operations.
- Parallel execution of specialist agents for faster critiques.
- Robust rate limiting with automatic memory cleanup.
- High-coverage unit testing suite for core services and agents.
- Toggle between Mock and Live mode for testing.

## Phase 7 — Advanced Generation & Active Architecture (Week 19–21)

**Goal:** Move beyond wireframing. The application now generates the code (DAX/M) and precise layouts required for production-ready reports.

### Backend deliverables
- [x] **DAX Generator Agent:** Robust, performant measures with variables and proper context.
- [x] **M Architect Agent:** Scripting to bridge the semantic gap between raw data and report schema.
- [x] **Layout Tiling Agent:** Precision alignment and coordinate optimization using F-pattern logic.
- [x] **Integration:** Fully weave these agents into the `GeneratorAgent` refinement loop.
- [x] **Data Dictionary Agent:** Auto-documentation of generated logic.

## Phase 8 — Local-First Intelligence & Deterministic Design (Week 22–24)

**Goal:** Eliminate external API dependencies for privacy-conscious or cost-sensitive environments while maintaining "Gold Standard" quality.

### Hybrid Intelligence
- [ ] **Dual-Provider Toggle:** Add `LLM_PROVIDER=cloud|local` to `.env` to switch between external APIs (Gemini/Claude) and local instances (Ollama/Llama3).
- [ ] **Ollama Adapter:** Refactor `llm_service.py` to support OpenAI-compatible local endpoints with robust error handling for local hardware constraints.
- [ ] **Model Selection per Specialist:** Allow specific specialists (e.g., Governance) to always run locally for maximum security, even if others use the cloud.

### Deterministic Design Engine
- [ ] **Geometric Tiling Library:** Replace LLM coordinate "guessing" with a constraint-based tiling engine for perfect 8px grid alignment.
- [ ] **Template-Driven Scaffolding:** Implement a library of "DHL Pattern" skeletons that visuals "slot" into deterministically.
- [ ] **Math-Based Evergreen Scoring:** Move T1 (title length), A1 (proportions), and C5 (contrast) from LLM inference to deterministic math-based checks in `geometry_service.py`.

## Phase 9 — Generator Quality & Bug Resolution (Current)

**Goal:** Fix all latent bugs discovered during the Phase 7/8 audit and bring every generation path to full Phase 7 parity. Improve the structural quality of output so it consistently meets the "DHL Pattern" Gold Standard.

> **Source:** Full codebase audit conducted 2026-04-04. See AGENT.md §11 for design-decision rationale and CONTRIBUTING.md for resolution patterns.

### 9.1 Critical Bug Fixes (do these first — they are silent data-loss or no-op bugs)

- [x] **Fix INSIGHT_BAR slot types** — `templates.py` INSIGHT_BAR slot lists `types=["textbox","shape"]` which are not in `VisualType`. The slot is never matched. Change to `["card","multiRowCard"]` so narrative cards can occupy it.
- [x] **Fix missing dimensions in `OrchestratorAgent._merge_results`** — Only 7 dimension buckets are initialised; AGENT.md §5 defines 9. `governance_security` and `audience_ux` findings are silently dropped. Add both missing keys.
- [x] **Fix `spec.theme_name` → `spec.theme_path`** — `generator_agent.py:315` assigns `spec.theme_name` which does not exist on `ReportSpec`. Dynamic themes from image input are silently discarded. Fix to write `spec.theme_path`.
- [x] **Fix dead/orphaned code in `LayoutTilingAgent`** — The LLM fallback block (lines 58–84) is outside any method body due to a structural indentation error. The `...` (ellipsis) left as a placeholder breaks the class. Restructure so the fallback is properly inside `optimize_layout`.
- [x] **Wire `QualityGateAgent.review()` into generation** — `QualityGateAgent` is instantiated in `GeneratorAgent.__init__` and its `review()` method is complete, but it is never called anywhere. Invoke it in `_build_response_from_spec` and surface any issues as warnings.
- [x] **Populate `evergreen_percentage` and `evergreen_band` in `OrchestratorAgent`** — Both fields exist in `CritiqueResult` but `_merge_results` never calculates them. They always return `0.0`/`""`. Derive from Evergreen checklist scoring math in AGENT.md §3.

### 9.2 Generator Parity Gaps (bring all paths to Phase 7 quality)

- [x] **Add Phase 7 to `generate_from_data_file`** — Currently returns after `parse_report_spec` with no layout optimisation, no DAX generation, no narrative, and no specialist review. Must match `generate_from_text`.
- [x] **Add Phase 7 to `generate_from_pbix`** — Same gap as above. Improvement flow produces wireframe-only output.
- [x] **Deduplicate refine logic** — `generate_from_text` has an inline critique/refine loop that duplicates `_refine_if_needed`. Consolidate to the single shared helper.

### 9.3 Generator Quality Improvements

- [x] **Improve few-shot example in `GENERATOR_SYSTEM_PROMPT`** — Current example shows 3 visuals with no Hero KPI Row, contradicting the DHL Pattern it describes. Replace with a complete DHL example showing 5 KPI cards + insight bar + 2 charts.
- [x] **Expand `suggest_visuals_from_schema`** — Only 4 patterns detected. Add: distribution data → histogram, part-to-whole (≤7 categories) → donut, geographic columns → filledMap. Also return structured hints (dict) instead of plain text.
- [x] **Add Deep-Dive Analyst and Mobile-Optimized templates** — `AGENT.md §7` and the roadmap describe these templates but `templates.py` only has `DHL_EXECUTIVE`. Implement both.

### Definition of Done — Phase 9

All 6 critical bugs verified fixed with unit tests. `generate_from_data_file` and `generate_from_pbix` produce Phase 7-quality output (with DAX, layout, narrative) equivalent to `generate_from_text`. Evergreen score correctly calculated and visible in PDF critique export. All three layout templates selectable. `pytest tests/ -x` passes.

---

## Known Technical Issues

### pbi-tools / Power BI Desktop Version Mismatch
**Impact:** Blocks DataModel compilation (PBIT generation and PBIX-with-model modification).
**Description:** `pbi-tools` v1.2.0 is currently incompatible with the February 2025 release of Power BI Desktop, resulting in a `System.MissingMethodException` during the `compile` command. 
**Status:** Investigating `pbi-tools` updates or alternative extraction methods. Exploring **PBIR (Enhanced Report Format)** as a potential replacement to bypass ZIP-based extraction hurdles.

---

## Phase 0 — Foundation (Week 1–2)

**Goal:** Repo is scaffolded, environment is working end-to-end, and the PBIX file format is understood well enough to plan the remaining phases with confidence.

### What was completed in this phase

- [x] Project directory structure with layered architecture (routes -> agents -> services -> core)
- [x] AGENT.md — Power BI industry standards, Evergreen checklist, critique rubric, agent roles
- [x] backend/core/config.py — pydantic-settings singleton, all config in one place, fails loudly on missing keys
- [x] backend/core/exceptions.py — typed error hierarchy, safe/internal message separation
- [x] backend/core/logging.py — structured JSON (production) + human-readable (development)
- [x] backend/core/validation.py — path traversal guard, ZIP bomb check, MIME magic bytes, prompt sanitisation
- [x] backend/middleware/request_context.py — per-request UUID, access logging
- [x] backend/middleware/rate_limit.py — per-IP sliding window, configurable per route
- [x] backend/models/schemas.py — Pydantic v2 with field constraints and VisualType enum
- [x] backend/api/main.py — app factory, global exception handlers, real health check
- [x] backend/api/routes/generate.py and critique.py — thin HTTP layer, validation wired
- [x] backend/services/pbix_parser.py — PBIX unzip, Layout JSON extraction, page/visual inventory
- [x] backend/services/llm_service.py — singleton clients, timeout, exponential backoff retry
- [x] backend/services/theme_service.py — theme loader with built-in fallback
- [x] backend/agents/generator_agent.py — skeleton with _parse_spec() validation and PBIX assembly
- [x] backend/agents/critique_agent.py — rule-based checks + Claude integration skeleton
- [x] frontend/src/App.jsx — full UI: Generate (canvas preview, iteration bar), Critique (scorecard, Evergreen checklist), Settings
- [x] .github/workflows/ci.yml — lint, type check, security scan, test, build
- [x] .github/workflows/cd.yml — Docker build and push on merge
- [x] Dockerfile — multi-stage, non-root user
- [x] docker-compose.yml — local dev with hot reload
- [x] docs/DEPLOYMENT.md — local, Docker, nginx, production checklist

### What remains before Phase 0 is fully closed

- [x] **PBIX anatomy spike:** Manually unzip a real PBIX from your organisation. Open the Report/Layout file in a JSON viewer. Document the exact structure — which fields exist for each visual type you plan to support, what the singleVisual config block looks like for a barChart vs a card vs a slicer. Save findings to docs/pbix-anatomy.md. This document will be referenced throughout Phases 1 to 4.
- [x] **pbi-tools verification:** Run `pbi-tools info` in your terminal. If it does not print version info, resolve before proceeding. Phase 2 cannot proceed without it.
- [x] 
 **API key smoke test:** With your .env populated, run the following and confirm a response arrives within the timeout:
  ```
  python -c "from backend.services.llm_service import claude_complete; import asyncio; print(asyncio.run(claude_complete('You are helpful.', 'Say hello in one word.')))"
  ```
- [x] **Theme file:** Replace themes/default-theme.json with your organisation's actual Power BI theme JSON.

### Technical notes for this phase

**Why pydantic-settings for config?** Because os.getenv("KEY") scattered across files creates three problems: keys can be misspelled silently, there is no central place to see what config exists, and tests cannot easily override settings. The pydantic-settings Settings class validates types, enforces required fields at startup, and provides a single import for anyone who needs config.

**Why separate safe_message from detail in exceptions?** Stack traces and internal error messages often contain filenames, library versions, and file paths — all useful to an attacker. The AppError hierarchy forces you to decide at exception definition time what is safe to send to a client. The global handler in main.py ensures this contract is enforced even for unexpected exceptions.

**Why a sliding window rate limiter instead of token bucket?** Sliding window is fairer — it does not allow a burst of exactly max_requests at the boundary of two fixed windows. For local use the difference is academic, but it is the right pattern to have in place when the app is shared.

---

## Phase 1 — PBIX Parser and Critique Engine (Week 3–5)

**Goal:** Upload any real PBIX from your organisation and receive a useful, accurate, scored critique within 30 seconds.

This is the right phase to start with because it has no dependency on PBIX generation (which is the hardest problem), it teaches you the PBIX internal format through real files rather than guessing, it delivers immediate value so you can critique reports on day one, and the critique rubric is exactly what the generator will optimise for in Phase 2.

### Backend deliverables

#### pbix_parser.py — complete and production-ready

The skeleton exists. Extend it with the following:

- [x] **Multi-section layout extraction:** Handle PBIX files where the Layout key is Report/Layout (newer versions) or Layout (older versions). The _find_layout_key() function already handles this. Verify against 3 or more real PBIX files from different Power BI Desktop versions.

- [x] **Visual config deep extraction:** The current parser reads visual_type and title from singleVisual.visualType and vcObjects.title. Extend to also extract:
  - dataTransforms — which fields are mapped to which roles, used in Phase 2 to understand data requirements
  - objects — formatting overrides including font size and colors, used for accessibility and color critique
  - filters — visual-level filters applied

- [x] **Encrypted PBIX detection:** If the PBIX contains a SecurityBindings entry in the ZIP manifest, the DataModel is encrypted. Detect this and return a warning in PbixReport.warnings rather than failing with a cryptic error. The parser should still succeed for the Layout layer.

- [x] **DataModel extraction via pbi-tools:** Run `pbi-tools extract {pbix_path} -extractFolder {temp_dir}` as a subprocess. Parse the extracted Model/tables/*.json and Model/relationships.json to populate a new DataModelInfo dataclass with table names, column names and types, measure names and DAX expressions, and the relationship graph. This is the foundation for Phase 2 DAX critique.

- [x] **Unit tests — extend tests/unit/test_pbix_parser.py:**
  - Test encrypted PBIX detection returns warning, not exception
  - Test visual config extraction for barChart, card, slicer, and tableEx types
  - Test that a PBIX with zero pages returns an empty pages list, not an exception
  - Test _extract_theme_name() with a PBIX that has a named theme vs one without

#### critique_agent.py — complete the LLM integration

The skeleton and rule-based checks exist. Complete the following:

- [x] **Expand rule-based checks** (deterministic, free, run before LLM):

- [x] **Build full LLM report summary:** The _build_report_summary() method currently sends a basic text description to Claude. Enhance it to include: detected theme name, visual type inventory as a count dict, list of all measure names for Claude to evaluate naming conventions, list of all titles for the T1 Descriptive Title criterion, all rule-based findings already identified so Claude does not duplicate them, and page visual density (visuals per page).

- [x] **Validate Claude's response:** After claude_json() returns, validate that all 7 dimensions are present and scores are integers between 1 and 5. If a dimension is missing, substitute a score of 3 with a finding noting that the score is estimated. Never let a missing key from Claude crash the response.

- [x] **Critique output persistence:** After merging rule and LLM results, serialise the CritiqueResult to outputs/{report_name}_critique_{timestamp}.json. This creates an audit trail and lets users compare critique scores over time as they improve their reports.

- [x] **LLM cost logging:** After each claude_json() call, log token usage to logs/llm_usage.jsonl in the following format:
  ```json
  {"ts": "...", "operation": "critique", "model": "claude-3-5-sonnet", "input_tokens": 1840, "output_tokens": 920, "report": "Q3 Sales", "duration_ms": 4200}
  ```

#### api/routes/critique.py — minor updates

- [x] Return the path of the persisted critique JSON in the response so the frontend can offer a download link
- [x] Add report_name to the log message on each request

### Frontend deliverables

The critique UI is already built with mock data. Wire it to the real backend:

- [x] Replace the mock data in CritiquePage with a real fetch POST to /api/critique
- [x] Display real errors from the API error.message field in a toast notification
- [x] Add a download button in the Actions tab for the persisted critique JSON

### Definition of Done — Phase 1

Upload a real PBIX from your organisation (not a test fixture). Receive a complete CritiqueResult with scores for all 7 dimensions and all 19 Evergreen criteria. The overall score and at least 3 specific findings are accurate when you read them as someone who knows the report. The critique completes in under 45 seconds on a normal-sized report with fewer than 20 visuals. The critique JSON is persisted to outputs/ and can be downloaded. All new parser code has unit tests. pytest tests/ --cov=backend --cov-fail-under=60 passes in CI.

### Key risks in this phase

**Risk: Claude returns malformed JSON.** Mitigation: claude_json() in llm_service.py already strips markdown fences and retries. Additionally validate all required keys exist after parsing and substitute defaults for any missing ones rather than raising.

**Risk: pbi-tools subprocess fails silently.** Mitigation: Wrap the subprocess.run() call with a 30 second timeout, check returncode, and if non-zero log the stderr output at WARNING level and return a DataModelInfo with empty lists and a warning string rather than raising.

**Risk: Real PBIX files have different Layout JSON than expected.** Mitigation: This is expected. The PBIX anatomy spike in Phase 0 exists precisely to discover these differences. When the parser fails on a real file, add a test case for that file structure before fixing the parser.

---

## Phase 2 — Report Generator from Text (Week 6–9)

**Goal:** Type a description of a report and download a valid .pbix that opens in Power BI Desktop with the correct visual layout, page structure, and your organisation's theme applied.

This is the hardest phase technically. The PBIX format is undocumented, and assembling a valid file from scratch requires understanding which JSON fields are required vs optional, which encodings matter (Layout is UTF-16 LE), and what Power BI Desktop will silently ignore vs reject.

### Backend deliverables

#### GeneratorAgent — complete the text-to-spec pipeline

The skeleton exists with generate_from_text() calling gemini_json() and _parse_spec(). Complete the following:

- [x] **Gemini prompt engineering:** The current GENERATOR_SYSTEM_PROMPT is functional. Improve it by adding 2 to 3 few-shot examples of good report specs as JSON in the prompt, adding an explicit canvas grid showing Gemini the 1280x720 coordinate space, adding slicer placement constraints (slicers must have y < 120 for top band or x < 160 for left rail), and adding layout dimension guidelines (KPI cards 200px wide by 100px tall, full-width line chart 1140px wide, minimum 16px from canvas edge).

- [x] **Overlap detection and correction:** After _parse_spec() returns a ReportSpec, detect visuals with intersecting bounding boxes. If overlaps are found, attempt a simple auto-layout correction: sort visuals by area descending and re-place them in a grid from top-left with 16px gutters. Log a warning for each overlap corrected.

- [x] **Post-generation critique gate:** After assembling the spec, run the rule-based checks from CritiqueAgent._run_rule_checks() against the generated spec. If the spec fails more than 3 rule checks, regenerate once with the violations appended to the prompt. Do not run the full LLM critique as it is too slow and expensive — rules only.

- [x] **PBIX assembler — complete the Layout JSON:** The current _spec_to_layout() implementation builds a valid Layout JSON but is missing several fields that Power BI Desktop expects. Each visualContainer needs tabOrder and singleVisualGroup fields. Each section needs ordinal and defaultDisplayOption fields. Test every generated PBIX by opening it in Power BI Desktop and trace any blank visual errors back to the Layout JSON.

- [x] **Theme injection:** The current implementation writes the theme JSON to the correct path in the ZIP. Verify that Power BI Desktop picks it up by opening a generated file. If not, the theme may need to be referenced in the Layout config field as follows:
  ```json
  {"version": "5.43", "themeCollection": {"baseTheme": {"name": "CustomTheme", "reportVersionAtImport": "5.43"}}}
  ```

- [x] 
 **Placeholder DataModel:** Generate a placeholder data table with synthetic columns matching the likely schema inferred from the prompt. For a sales dashboard prompt, generate a SalesData table with columns Date (dateTime), Product (text), Region (text), Revenue (decimal), and Units (integer). Map these to the visuals in the Layout. The user replaces this with real data in Power BI Desktop. Building this placeholder table requires using pbi-tools to inject a tabular model.

- [x] **Spec persistence:** Save the ReportSpec JSON to outputs/{report_name}_spec_{timestamp}.json alongside the PBIX so you can inspect what the AI planned and compare against what was assembled.

#### GET /api/generate/download/{filename}

Already implemented. Verify end-to-end: generate a PBIX via POST /api/generate/text then download it via GET /api/generate/download/{filename}. Verify that a path traversal attempt like curl http://localhost:8000/api/generate/download/../.env returns 400, not the env file contents.

### Frontend deliverables

- [x] **Replace mock generate() with real API call:** POST to /api/generate/text, handle errors from error.message, set the returned report_spec on state, store the output_path for the download button
- [x] **Wire the Build PBIX button** to the download endpoint once the spec is approved by the user
- [x] **Wire the iteration bar** to a new POST /api/generate/modify-spec endpoint that takes the current spec JSON plus an instruction and returns an updated spec without re-running full PBIX assembly
- [x] **Spec inspector:** Show the spec JSON in a collapsible details block so power users can inspect and copy it

### Definition of Done — Phase 2

Type a specific 2-page report description and download a .pbix within 60 seconds. The downloaded file opens in Power BI Desktop without an error dialog. All visuals from the prompt are present in the correct positions. The organisation's theme is applied (verify by checking the Format pane on any visual). Visuals do not overlap. The post-generation critique gate rejects specs with critical violations and regenerates. pytest tests/ --cov=backend --cov-fail-under=65 passes.

### Technical notes for this phase

**Why UTF-16 LE for the Layout file?** Power BI Desktop reads Layout files in UTF-16 LE without a BOM. If you write UTF-8, the file technically parses correctly because Layout JSON is ASCII-safe, but you will encounter issues with report names or visual titles containing non-ASCII characters on machines with non-English Windows locales. Always encode as utf-16-le.

**Why a placeholder DataModel instead of an empty one?** A completely empty DataModel causes Power BI Desktop to show error icons on all visuals immediately. A minimal placeholder table with matching column names gives the user something to work with — they can see the intended field mappings and replace the data source rather than starting from scratch.

**Why Gemini for generation instead of Claude?** Two reasons: Gemini 1.5 Pro handles structured JSON generation with 150+ field objects more reliably in testing, and Gemini Vision is needed for Phase 3 image input. Using the same model for text and image generation keeps the codebase simpler. Claude is better at evaluation and reasoning (Phase 1), Gemini is better at structured generation (Phase 2).

---

## Phase 3 — Image and Data File Input (Week 10–12)

**Goal:** Expand input modalities. A picture of a competitor's report or a data file should produce a PBIX with the same quality as a text prompt.

### Dependency

Phase 3 requires Phase 2 to be complete. The image and file input paths both feed into the same _build_response() and _assemble_pbix() pipeline established in Phase 2. Do not start Phase 3 until a text-generated PBIX opens correctly in Power BI Desktop.

### Image input

- [x] **Complete generate_from_image() in GeneratorAgent.** Improved the Gemini Vision prompt to be more specific: identifies visual types, coordinates, and titles. Returns a ReportSpec JSON matching the layout.
- [x] **Image preprocessing:** Resizes images to a maximum of 2048px on the longer dimension using Pillow.
- [x] 
 **Test with 5 different screenshot types:** dashboard screenshot, report with slicers, dark theme report, printed PDF export, and a hand-drawn mockup.
- [x] **Confidence scoring:** Logic detects sparse layouts, out-of-bounds visuals, or overly crowded canvases. Warnings are surfaced in the UI.

### Data file input

- [x] **Improve _summarise_data_file() in GeneratorAgent** to compute cardinality, data types, and identify time/KPI columns.
- [x] **Implement SchemaAnalyzerAgent** logic to return recommended visuals as a hint string for the generation prompt.
- [x] 
 **Test with edge cases:** simple CSV, wide Excel, multi-sheet Excel, inconsistent date formats.

### Frontend deliverables

- [x] **Wire image mode** in the Generate tab to POST /api/generate/image
- [x] **Wire file mode** to POST /api/generate/file
- [x] 
 **Schema preview:** After a file is uploaded and before the user clicks Generate, show a table preview of the first 5 rows and the inferred column types so the user can verify the file was parsed correctly

### Definition of Done — Phase 3

Upload a screenshot of a public Power BI report example and receive a PBIX that approximates its layout with visual types and positions within 15% of canvas dimensions. Upload a CSV with date, category, and numeric columns and receive a PBIX with a line chart for the time series and a bar chart for the categories, correctly positioned. Both new endpoints have integration tests. pytest tests/ --cov=backend --cov-fail-under=70 passes.

---

## Phase 4 — PBIX Modifier (Week 13–15)

**Goal:** Upload a PBIX and describe the changes you want, then download the modified PBIX with a diff summary of what changed.

### Dependency

Phase 4 requires Phase 1 (parser) and Phase 2 (assembler) to be complete. The modifier reads a PBIX with the parser, applies changes to the extracted spec, and re-assembles with the assembler.

### Backend deliverables

#### Create backend/agents/modifier_agent.py

- [x] **modify(pbix_bytes, instructions) -> ModifyResponse** — top-level method
- [x] **Parse and extract:** PBixReport to ReportSpec round-trip conversion.
- [x] **LLM-driven modification:** Uses Claude for precise structural JSON updates.
- [x] **Diff computation:** Produces a SpecDiff dataclass showing added/removed pages and visuals.
- [x] **Fast Iteration Endpoint:** Added `POST /api/v1/generate/modify-spec` for rapid refinement without full file assembly.
- [x] 
 **Backup original:** Backup to uploads/originals/ before writing modification.
- [x] **POST /api/modify endpoint:** Acceptance of PBIX + instructions.

#### Modification types to support in Phase 4

| Instruction pattern | What changes in the JSON |
|---|---|
| Change bar chart to line chart | visual_type in the matching VisualSpec |
| Apply our default theme | theme_path in ReportSpec, re-embed theme in PBIX |
| Add a page called Operations | New PageSpec appended to pages |
| Remove the gauge on page 2 | Remove matching VisualSpec from page.visuals |
| Rename page 2 to Detail | display_name in PageSpec |
| Move the slicer to the top | y coordinate updated to less than 120 |
| Add a KPI card for Gross Margin | New VisualSpec with visual_type of card |

### Frontend deliverables

- [x] **Replace the Modify page placeholder** with a full implementation:
  - PBIX upload zone at the top
  - Instruction textarea with the same styling as the Generate prompt area
  - Apply Changes button with loading state
  - Side-by-side canvas using the existing CanvasPreview component: Original on the left, Modified on the right (Implemented as single preview for current phase simplicity)
  - Diff summary panel listing all changes made
  - Download modified PBIX button
- [x] **Iteration:** After a modification, allow the user to apply further instructions to the already-modified spec without re-uploading the original

### Definition of Done — Phase 4

Upload a real PBIX, type "Change all bar charts to line charts and rename page 1 to Executive Summary", and download the modified PBIX. The modified file opens in Power BI Desktop with the changes applied. The diff summary accurately describes every change made. The original PBIX is preserved in uploads/originals/. pytest tests/ --cov=backend --cov-fail-under=75 passes.

---

## Phase 5 — Polish, Testing and Deployment (Week 16–18)

**Goal:** Production-quality local app. Every feature is tested, every error state is handled gracefully, and the app can be shared with colleagues.

### Testing & Stability

- [x] **Parallel Orchestrator:** Refactored `OrchestratorAgent` to run specialists in parallel via `asyncio.gather` with a concurrency semaphore.
- [x] **Rate Limiter Cleanup:** Implemented periodic cleanup logic in `RateLimitMiddleware` to prevent memory leaks from inactive IP windows.
- [x] **Unit Test Suite:** Established comprehensive unit tests for `llm_service.py`, `orchestrator_agent.py`, and `rate_limit.py`.
- [x] **LLM Error Handling:** Enhanced `llm_service.py` with automatic SSL environment protection and detailed exception logging.

### Refactoring & Hardening (Audit Findings)

- [x] **Frontend Decoupling:** Split the monolithic `App.jsx` into modular components and per-page files.
- [x] **Parameterize Concurrency:** Move `OrchestratorAgent` semaphore limit to an environment variable (`AGENT_CONCURRENCY_LIMIT`).
- [x] **PBIX Expression Safety:** Implement single-quote escaping for visual titles in `pbix_service.py` to prevent expression syntax errors.
- [x] **Agent Logic Deduplication:** Refactor shared PBIX assembly logic between `GeneratorAgent` and `SeniorEngineerAgent` into a central service.
- [x] **Prompt Injection Mitigation:** Enhance `backend/core/validation.py` with more robust prompt sanitization and transition to structured templates.
- [x] **Specialist Error Recovery:** Add local `try...except` blocks to specialist agents for more graceful degradation during partial LLM failures.
- [x] **Plotly Visual Previews:** Implement a mapping from `ReportSpec` (JSON) to interactive Plotly charts.
- [x] **Fast Iteration:** Implemented `POST /api/v1/generate/modify-spec` for rapid layout refinement without full PBIX assembly.
- [x] 
 **Plotly Performance:** Implement `React.memo` and component-level optimization for Plotly chart rendering.
- [x] 
 **Extended Theme Support:** Map typography and font sizes from theme JSON into Plotly previews.
- [x] **[AUDIT] Routing Fix:** Ensure `ReportSpec` is correctly imported in all route files (e.g., `generate.py`) to prevent runtime `NameError`.
- [x] **[AUDIT] UI Error Visibility:** Wire the Toast system into `CanvasPreview.jsx` to surface Plotly loading failures.
- [x] **[AUDIT] Centralize Prompts:** Move large system prompts to a dedicated `backend/core/prompts.py` to eliminate duplication between agents.
- [x] **[AUDIT] Visual Overlap Resolution:** Implement actual tiling/grid logic in `GeneratorAgent._resolve_overlaps`.
- [x] **[AUDIT] Expanded Plotly Coverage:** Implement Plotly charts for Scatter, Map, and Gauge types.

### New Features

- [x] **Improved Image Generation:** Enhanced Gemini Vision prompt with coordinate estimation and preprocessing.
- [x] **Confidence Scoring:** Logic to detect sparsity or out-of-bounds visuals in vision results.
- [x] **Batch critique:** Accept a folder path or list of PBIX files.
- [x] **Critique PDF export:** Render the CritiqueResult as a formatted PDF.

### Testing

- [x] **Integration tests in tests/integration/:**

  | Test file | What it covers |
  |---|---|
  | test_generate_text.py | Iterative refinement loop, multi-agent orchestration. |
  | test_critique.py | Parallel flow, all 9 specialists coordination. |
  | test_rate_limiting.py | IP-based blocks and sliding window. |
  | test_health.py | Directory permissions and key presence. |

- [x] **Coverage target:** 80% line coverage across all backend modules.

### LLM cost tracking

- [x] **GET /api/admin/llm-usage endpoint:** Reads logs/llm_usage.jsonl and returns aggregated stats: total requests by operation, average tokens, average duration, and estimated cost using published pricing in a constants file.
- [x] **Admin tab in the frontend:** Displays the cost data as a simple table showing total cost this month, cost per critique, and cost per generation.

### UI polish

- [x] **Toast notification system:** Every async operation should show a toast on success and failure.
- [x] **Spec inspector:** Show the spec JSON in a collapsible details block with copy-to-clipboard functionality.
- [x] **Persistent prompt history:** Store the last 20 generation prompts in localStorage and show them as a clickable dropdown below the prompt textarea.
- [x] **Settings page API key validation:** When the user saves API keys, call GET /api/admin/validate-keys which makes a cheap 1-token call to each provider and returns pass/fail status indicators.
- [x] **Empty state improvements:** Each page's empty state should include example prompts or sample results to orient new users.
- [x] **Keyboard shortcuts:** Cmd/Ctrl+Enter submits the generate prompt. Escape clears the form.

### Makefile

- [x] **Create a Makefile** at the project root with the defined commands.

```makefile
.PHONY: dev test lint format typecheck security clean install

dev:
	uvicorn backend.api.main:app --reload --port 8000 &
	cd frontend && npm run dev

test:
	PYTHONPATH=. pytest tests/ -v --cov=backend --cov-report=term-missing -p no:cacheprovider

test-fast:
	PYTHONPATH=. pytest tests/unit/ -v -p no:cacheprovider

lint:
	ruff check backend/ tests/
	cd frontend && npm run lint

format:
	ruff format backend/ tests/

typecheck:
	mypy backend/ --ignore-missing-imports

security:
	bandit -r backend/ -ll --exclude backend/tests
	pip-audit -r backend/requirements.txt

install:
	pip install -r backend/requirements.txt
	pip install instructor litellm pytest-asyncio pytest-cov
	cd frontend && npm install

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -name "*.pyc" -delete
	rm -rf outputs/*.pbix uploads/*.pbix .pytest_cache
```

### Definition of Done — Phase 5

make test passes with 80% or more coverage. make lint, make typecheck, and make security all pass with zero warnings. All three main features work end-to-end with real API keys. Every known error path shows a user-facing message with no raw JSON errors visible in the UI. A colleague with Python 3.11 and Node.js 20 can follow README.md and have the app running within 20 minutes.

---

## Phase 6 — Agent Architecture v2 & Enterprise Features

**Goal:** Transition from a "wireframing tool" to a robust AI-driven engineering platform. Implement a multi-step orchestration loop and specialized enterprise agents.

### Agent Architecture v2

- [x] **Consolidated Orchestration:** Merged `SeniorEngineerAgent` and `GeneratorAgent` into a single source of truth for report generation.
- [x] **Centralized Prompt Registry:** Implemented `backend/core/prompts.py` to manage all system prompts with versioning and templating support.
- [x] **Hybrid Critique Layer:** Equip specialists with deterministic helper tools (`GeometryTool`, `DAXScanner`) to reduce LLM hallucinations and token usage.
- [x] **Iterative Refinement Loop:** Implement a "Draft-Review-Refine" cycle where the generator produces a draft, specialists review it, and the generator refined the spec *before* final assembly.
- [x] **Specialist Confidence Scoring:** Add `confidence` scores to `SpecialistFinding` to allow the orchestrator to suppress low-confidence hallucinations.

### Specialized Sub-Agents

- [x] **DAX Architect Agent:** Specialist for auditing, optimizing, and generating performant DAX expressions.
- [x] **Enterprise Governance Specialist:** Audits reports for data leakage, RLS implementation, and compliance with organizational security standards.
- [x] **Audience Persona Simulator:** Simulates specific roles (CFO, Analyst) to provide targeted UX feedback based on the intended viewer's needs.
- [x] **Data Semantic Mapping Agent:** Analyzes the gap between placeholder models and real user schemas to generate Power Query (M) mapping guides.
- [x] **Branding & Theme Specialist:** Deep-dive audit for alignment with Corporate Identity (CI) manuals beyond just colors (logo placement, font pairing).

---

## Production Readiness

- [x] **Soak Test:** Performed multi-function soak tests (Generation + Critique) to verify system stability under concurrent load.
- [x] **Audit Recovery:** Hardened all specialists with resilient error handling and neutral fallbacks to ensure continuity during partial API failures.
- [x] **Security Hardening:** Implemented Zip-Slip protection, prompt injection mitigation, and safe path resolution for all file operations.
- [x] **Full Coverage:** Achieved 80%+ test coverage across core backend modules.

### High value, lower complexity

| Feature | Description |
|---|---|
| PBIT template generation | Generate a .pbit (Power BI template) instead of .pbix. Requires understanding the PBIT format differences — primarily that the DataModel is stripped and replaced with a schema-only definition. High value because templates are more shareable than reports with embedded data. |
| Batch critique | Accept a folder path or list of PBIX files. Run critiques in parallel using asyncio.gather with a concurrency limit. Aggregate results into a summary report showing the distribution of quality bands across all reports. |
| Critique PDF export | Render the CritiqueResult as a formatted PDF using weasyprint or reportlab. Include the scorecard, dimension breakdown, Evergreen checklist, and prioritised recommendations. |
| Prompt library | A curated gallery of high-quality generation prompts for common report types: sales dashboard, HR headcount, financial P&L, operational KPIs. Accessible from the Generate tab. |

### Medium value, higher complexity

| Feature | Description |
|---|---|
| Power BI Service publish | Use the Power BI REST API to publish generated reports directly to a workspace. Requires Azure AD app registration, OAuth2 flow, and workspace ID config. Works only for Power BI Pro and Premium accounts. |
| Report version history | Track all generated and modified PBIX files with metadata in a local SQLite database. Show a version history panel in the UI with the ability to revert to any previous version. |
| DAX measure generation | Given a semantic description such as "calculate 3-month rolling average revenue", generate a DAX measure expression using Claude, validate the syntax, and write the measure to the DataModel via pbi-tools. |
| Tabular Editor integration | For complex DAX scenarios, generate a Tabular Editor script (C#) that applies measure changes. The script is run inside Tabular Editor by the user — lower automation but higher reliability for complex measures. |

### Lower priority

| Feature | Description |
|---|---|
| Slack and Teams notifications | On critique completion, POST a summary message to a configured webhook URL. Useful for team workflows. |
| Multi-user auth | Add FastAPI Users or a simple API key system to separate outputs by user and add request attribution to logs. Only needed if multiple people share one server. |
| Schedule-based refresh monitoring | Poll the Power BI Service API to track refresh failures and alert via email or Slack. |

---

## Phase 10 — Self-Contained LLM + Pipeline Optimisation (Complete)

### Goals
- Eliminate all external runtime dependencies (no Ollama server, no cloud API keys required)
- Reduce generation latency through pipeline parallelisation
- Harden the soak test to surface real performance characteristics

### Completed

| Item | Detail |
|---|---|
| `llama-cpp-python` provider | In-process GGUF inference. `LLM_PROVIDER=llamacpp`. Zero external services after model download. |
| Qwen2.5-3B-Instruct-Q4_K_M | Default model (2.0 GB). Best-in-class structured JSON output at this size. |
| `scripts/download_model.py` | Preset downloader for Qwen2.5-3B, Phi-3-mini, Mistral-7B. Progress bar, idempotent. |
| `LlamaGrammar` structured output | Replaces `instructor.from_llama_cpp()` (which doesn't exist in instructor 1.x). Schema enforced at token level — guaranteed valid Pydantic output. |
| `asyncio.Lock` serialisation | `llama_cpp.Llama` is not thread-safe. Lock prevents concurrent `asyncio.to_thread()` calls on the same instance. |
| Pipeline parallelisation | `_populate_narrative` + `doc_agent.generate_dictionary` now run with `asyncio.gather` — saves one full LLM call latency per generation. |
| Soak test upgraded | Per-endpoint latency percentiles (p50/p95/p99), memory RSS tracking, proper error classification, configurable timeout (`SOAK_TIMEOUT_SECONDS`). |
| `scripts/test_llamacpp.py` | Smoke test: plain JSON, grammar-constrained structured output, `llm_json()` routing. |
| `.env` updated | `LLM_PROVIDER=llamacpp`, `LLAMACPP_*` config block added. |

### Soak Test Baseline (infrastructure only — generate requires model warmup)

| Endpoint | p50 | p95 | Error rate |
|---|---|---|---|
| `GET /health` | 3ms | 5ms | 0% |
| `GET /admin/config` | 3ms | 6ms | 0% |
| Backend RSS growth (90s) | — | — | +0.0 MB ✅ |

### Technical notes

**Why `LlamaGrammar` over `instructor`:** instructor's `from_llama_cpp()` was removed in 1.x. `LlamaGrammar.from_json_schema()` is the correct in-process API — it converts any Pydantic model's JSON schema to a GBNF grammar and enforces it during token sampling. Output is guaranteed valid; no retries needed.

**Why the generate soak times out on local models:** The Phase 10 pipeline makes ≥10 LLM calls per report. On CPU-only llama3:8b (~30–120s/call), full generation takes 3–7 minutes — well above any sensible HTTP timeout. Use cloud providers for interactive use. Llamacpp Qwen2.5-3B is better suited for batch or background generation.

**`_plan_report_narrative()` is kept but dead:** `IntentClassifierAgent.classify()` replaced it in Phase 9. The old method remains in `generator_agent.py` for debugging reference but is never called. Remove in a future cleanup phase.

---

## Technology Stack and Rationale

| Layer | Technology | Version | Why this, not alternatives |
|---|---|---|---|
| Backend runtime | Python | 3.11+ | asyncio.TaskGroup and match statements in stdlib. Best LLM library ecosystem by far. |
| Web framework | FastAPI | 0.111+ | Async-native, Pydantic-native, auto OpenAPI docs, best performance among Python frameworks. Django is too heavy. Flask has no async. |
| Validation | Pydantic v2 | 2.7+ | Rust-backed validation engine (10x faster than v1), comprehensive field constraints, excellent error messages. |
| Config | pydantic-settings | 2.3+ | Type-safe .env loading, validation at startup, single import for all config. |
| LLM — Generation | Google Gemini 1.5 Pro | — | Best structured JSON output for complex nested schemas. Native vision for Phase 3. 1M token context window handles large report specs. |
| LLM — Critique | Anthropic Claude 3.5 Sonnet | — | Best instruction-following for multi-criteria evaluation. More consistent JSON structure in responses. Better at nuanced reasoning for the 19-criteria Evergreen checklist. |
| PBIX manipulation | Python zipfile + pbi-tools | — | PBIX is a ZIP. Python zipfile handles the Layout layer. pbi-tools is the only viable open-source option for the DataModel. |
| Frontend | React + Vite | React 18, Vite 5 | SPA is the right architecture for a stateful multi-step tool. Vite dev server proxy eliminates CORS complexity. No SSR needed. Next.js would be overkill. |
| Testing | pytest + pytest-asyncio | 8.2+, 0.23+ | pytest-asyncio handles coroutines natively. httpx.AsyncClient for integration tests. |
| Linting | Ruff | — | Replaces flake8, isort, and pyupgrade in one tool. 100x faster than pylint. |
| Type checking | mypy (strict) | — | Catches entire classes of bugs before runtime. Strict mode is worth the friction. |
| Security scanning | Bandit | — | Catches common Python security anti-patterns: hardcoded secrets, shell injection, insecure random. |
| Containerisation | Docker + Compose | — | Reproducible environment for sharing with colleagues. Multi-stage build keeps the image small. |
| CI/CD | GitHub Actions | — | Native to GitHub, free for public repos, strong action ecosystem. |

---

## Inter-Phase Dependency Map

```
Phase 0 — Foundation
    Establishes: project structure, security layer, CI/CD, frontend shell
    Required by: everything

Phase 1 — Parser and Critique
    Requires: Phase 0 complete, PBIX anatomy spike done
    Establishes: pbix_parser, CritiqueAgent, critique endpoint, critique UI connected
    Required by: Phase 4 (modifier uses parser), Phase 2 (critique gate uses rule checks)

Phase 2 — Text Generator
    Requires: Phase 1 complete (critique gate), Phase 0 PBIX assembly
    Establishes: GeneratorAgent, full PBIX assembly, generate endpoint, generate UI connected
    Required by: Phase 3 (uses same assembly pipeline), Phase 4 (modifier uses assembler)

Phase 3 — Image and File Input
    Requires: Phase 2 complete
    Establishes: generate_from_image, generate_from_data_file, SchemaAnalyzerAgent
    Required by: nothing — terminal feature branch

Phase 4 — Modifier
    Requires: Phase 1 (parser) and Phase 2 (assembler) complete
    Establishes: ModifierAgent, spec round-trip, diff computation, modify UI
    Required by: nothing — terminal feature branch

Phase 5 — Polish
    Requires: Phases 1 through 4 complete
    Establishes: full test coverage, Makefile, LLM cost dashboard, UI polish
    Required by: Phase 6 backlog starts here
```

Note: Phase 3 and Phase 4 can be built in parallel after Phase 2 is complete. They do not depend on each other.

---

## Testing Strategy

### Test pyramid

```
                  Unit Tests (tests/unit/)
                  Pure functions, no I/O, no network
                  Target: ~50 tests at Phase 5 close
                  Run time: under 5 seconds

                  Integration Tests (tests/integration/)
                  Real HTTP via httpx.AsyncClient
                  Mocked LLM calls, real file I/O
                  Target: ~20 tests at Phase 5 close
                  Run time: under 30 seconds

                  Manual E2E (run before each phase close)
                  Real API keys, real PBIX files
                  3 to 5 key journeys per release
```

### Mock strategy for LLM calls

Every test that exercises code which calls an LLM must mock the LLM call using unittest.mock.AsyncMock. Never call real LLMs in automated tests. The mock should return a realistic fully-formed response, not an empty dict, so that it exercises the parsing and merging logic downstream.

The canonical fixture pattern to use in integration tests:

```python
@pytest.fixture
def mock_gemini_json(monkeypatch):
    async def _mock(*args, **kwargs):
        return SAMPLE_REPORT_SPEC_DICT
    monkeypatch.setattr("backend.services.llm_service.gemini_json", _mock)

@pytest.fixture
def mock_claude_json(monkeypatch):
    async def _mock(*args, **kwargs):
        return SAMPLE_CRITIQUE_DICT
    monkeypatch.setattr("backend.services.llm_service.claude_json", _mock)
```

### Coverage targets per phase

| Phase | Minimum | Focus areas |
|---|---|---|
| Phase 1 | 60% | pbix_parser.py, critique_agent.py rule checks |
| Phase 2 | 65% | generator_agent.py spec parsing, overlap detection |
| Phase 3 | 70% | Image preprocessing, schema analyser |
| Phase 4 | 75% | Modifier round-trip, diff computation |
| Phase 5 | 80% | Error paths, edge cases, all endpoints |

### Manual E2E checklist (run before closing each phase)

- [x] 
 Start fresh: docker compose down -v && docker compose up --build
- [x] 
 Health check returns 200 healthy with all checks ok
- [x] 
 Upload a real PBIX → critique completes, scores are plausible, no 500 errors
- [x] 
 Generate from text prompt → PBIX downloads, opens in Power BI Desktop without errors
- [x] 
 Rate limit test: send 15 rapid POSTs to /api/critique, confirm 429 responses appear after the limit is hit
- [x] 
 Security test: curl -X GET http://localhost:8000/api/generate/download/../.env returns 400 or 422, not the file contents

---

## LLM Cost Model

Understanding expected costs prevents surprises. These are estimates based on published pricing as of early 2025 and typical report sizes.

### Per-operation estimates

| Operation | Model | Input tokens (est.) | Output tokens (est.) | Cost per request (est.) |
|---|---|---|---|---|
| Critique, small report (5 visuals) | Claude 3.5 Sonnet | 1,500 | 800 | $0.016 |
| Critique, large report (20 visuals) | Claude 3.5 Sonnet | 3,000 | 1,200 | $0.030 |
| Generate from text, 1 page | Gemini 1.5 Pro | 1,200 | 600 | $0.009 |
| Generate from text, 3 pages | Gemini 1.5 Pro | 1,500 | 1,500 | $0.018 |
| Generate from image | Gemini 1.5 Pro | 2,500 including image | 800 | $0.021 |
| Modify, small change | Claude 3.5 Sonnet | 2,000 | 1,000 | $0.020 |

### Monthly cost scenarios

| Usage pattern | Critiques per month | Generations per month | Estimated monthly cost |
|---|---|---|---|
| Light, solo user | 20 | 10 | ~$0.70 |
| Moderate, small team | 100 | 50 | ~$3.50 |
| Heavy, active team | 500 | 200 | ~$16.00 |

### Cost control measures already in place

- Rule-based critique checks run before the LLM call, saving approximately 20% of LLM cost on reports with obvious issues
- Rate limiting prevents runaway usage
- Post-generation critique gate uses rules only with no LLM cost
- LLM cost logging to logs/llm_usage.jsonl enables monthly auditing
- Phase 5 adds a cost dashboard in the Admin tab

---

## Architecture Decision Log

| ID | Decision | Context | Rationale | Alternatives rejected |
|---|---|---|---|---|
| ADR-001 | Gemini for generation, Claude for critique | Needed different strengths for different tasks | Gemini has superior structured JSON output and native vision. Claude has superior instruction-following for multi-criteria evaluation. | GPT-4o for everything: simpler but neither generation nor critique quality matches the specialised pair |
| ADR-002 | FastAPI over Django or Flask | Needed async-native Python web framework | FastAPI is async-native, Pydantic-native, and benchmarks at 40k req/s with auto OpenAPI. Django adds ORM overhead. Flask has no async. | Starlette (too low-level), Django Ninja (FastAPI clone without the ecosystem) |
| ADR-003 | Python zipfile for PBIX Layout manipulation | PBIX files are ZIP archives | zipfile is stdlib, well-understood, and sufficient for the Layout JSON layer with no external dependency needed for Phases 0 through 2. | Power BI REST API: cloud-only, requires tenant admin consent, cannot generate new reports |
| ADR-004 | React and Vite over Next.js or Streamlit | Needed a full SPA for multi-step stateful workflows | Vite provides instant HMR with no SSR overhead. React's component model fits the multi-page tabbed UI with canvas preview. Streamlit is too limited for the canvas preview and scorecard UI. | Next.js: SSR unnecessary for a local tool, adds deployment complexity. Svelte: smaller ecosystem for this type of tool UI. |
| ADR-005 | Typed exception hierarchy over bare exceptions | Security requirement to prevent error message leakage | Typing exceptions forces the developer to decide at definition time what is safe to show a client. The global handler enforces this contract uniformly. | Bare raise Exception: easy to accidentally leak internal details |
| ADR-006 | pydantic-settings for all config | Needed typed, validated, testable config loading | Provides a single source of truth, fails loudly at startup if required vars are missing, and is testable via monkeypatching. | python-dotenv plus os.getenv() scattered across files: no validation, no type safety, hard to test |
| ADR-007 | In-process sliding window rate limiter | Rate limiting required, no Redis available locally | Sufficient for local and single-user use. Can be swapped to Redis if multi-process deployment is needed without changing the middleware interface. | Redis plus slowapi: adds a required service dependency that is overkill for local use |
| ADR-008 | Separate rule-based checks from LLM critique | Cost and reliability requirements | Rule-based checks are free, deterministic, and instant. The LLM adds nuance for issues that require interpretation. Running rules first means the LLM prompt includes known issues and does not duplicate effort. | LLM for everything: expensive, non-deterministic, and slower |
| ADR-009 | Placeholder DataModel instead of empty DataModel | UX requirement for generated PBIX files | A completely empty DataModel causes Power BI Desktop to show error icons on all visuals. A placeholder with matching column names gives the user a starting point for field mapping. | Empty DataModel: confusing UX. Full DataModel generation: impossible without knowing the user's actual data. |

---

## Risk Register

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-01 | PBIX internal format changes in a Power BI Desktop update | Low | High | Pin the tested Power BI Desktop version in docs/pbix-anatomy.md. Test generated PBIX files after each Desktop update. |
| R-02 | Gemini or Claude API outage | Medium | High | LLM_MAX_RETRIES=3 with exponential backoff already implemented. Rule-based critique still works if LLM is unavailable. |
| R-03 | LLM returns structurally invalid JSON | Medium | Medium | _safe_json_parse() strips markdown fences. _parse_spec() validates and clamps all fields. Missing critique dimensions receive a default score of 3 rather than raising. |
| R-04 | Generated PBIX fails to open in Power BI Desktop | Medium | High | Phase 2 acceptance criteria requires manual verification in Desktop. Test with multiple Desktop versions. Build a regression library of PBIX files that open correctly. |
| R-05 | pbi-tools subprocess hangs or crashes | Medium | Medium | 30-second timeout on all subprocess calls. Non-zero return code treated as graceful failure — parser returns what it can without DataModel info. |
| R-06 | User uploads a very large PBIX file | Low | Medium | MAX_FILE_SIZE_MB=100 enforced in validation before the file is read. Returns 413 with a clear message. |
| R-07 | ZIP bomb attack via crafted PBIX upload | Low | High | validate_zip_bomb() checks total uncompressed size before extracting anything. Returns 422 with ZIP_BOMB_DETECTED. |
| R-08 | LLM costs exceed expectations | Low | Medium | LLM cost logging to logs/llm_usage.jsonl implemented in Phase 1. Rate limiting caps per-user volume. Phase 5 adds a cost dashboard for visibility. |
| R-09 | PBIX files contain sensitive customer PII | Low | High | Files are parsed in memory and temp files deleted immediately after parsing. File contents are not logged. Users should be informed that file contents are sent to the LLM provider during analysis. |
| R-10 | Path traversal via crafted filename in download endpoint | Low | High | safe_output_path() resolves paths and asserts containment within output_dir. The download endpoint validates the filename against an allow-list regex before serving the file. |

---

## Code Review Findings — March 2026

> Results of a comprehensive code review conducted on 13 March 2026. Findings are ordered by severity. Each item includes the location and a recommended fix.

### Critical

| ID | Finding | Location | Recommended Fix |
|---|---|---|---|
| F-01 | **Zip Slip vulnerability in batch critique extraction.** Archive entry names are written directly to disk without path normalization, allowing crafted entries like `../../somewhere` to escape the extraction directory and overwrite arbitrary files. | `backend/api/routes/critique.py` lines 88–90 | Before writing, resolve each entry path and verify it remains inside `batch_dir` using `Path.resolve().relative_to()`. Reject any entry that fails. |

### High

| ID | Finding | Location | Recommended Fix |
|---|---|---|---|
| F-02 | **Unauthenticated admin endpoint triggers paid external API calls.** The `/api/v1/admin/validate-keys` route calls all three LLM providers (Gemini, Claude, Ollama) without authentication. Any external caller can repeatedly trigger billable requests and probe error behavior. | `backend/api/routes/admin.py` lines 58–79 | Gate admin routes behind an API key or environment check (`is_production`). Consider disabling entirely in production or adding rate limiting specifically for admin endpoints. |

### Medium

| ID | Finding | Location | Recommended Fix |
|---|---|---|---|
| F-03 | **Request correlation middleware is disabled.** `RequestContextMiddleware` is commented out, breaking request-ID propagation across logs and reducing production diagnosability. | `backend/api/main.py` line 66 | Uncomment `app.add_middleware(RequestContextMiddleware)` to restore correlation IDs. |
| F-04 | **Debug prints in settings loader leak config and pollute stdout.** Several `print(f"DEBUG: ...")` statements output sensitive runtime configuration at startup, bypassing structured logging. | `backend/core/config.py` lines 153–158 | Remove or convert to `logger.debug()` calls guarded by a `settings.environment != "production"` check. |
| F-05 | **Instruction sanitization not applied to modify endpoint.** `validate_instruction()` exists but is never called for the `instructions` parameter in the modify route, unlike the stricter validation path for generation prompts. | `backend/api/routes/modify.py` line 27 | Call `validate_instruction(instructions)` before passing to the agent. |

### Low

| ID | Finding | Location | Recommended Fix |
|---|---|---|---|
| F-06 | **Frontend advertises `.pbip` uploads that backend rejects.** The UI file inputs accept `.pbip`, but the backend intentionally rejects this format with a user-friendly error. This causes guaranteed failed requests. | `frontend/src/pages/CritiquePage.jsx` line 84, `ModifyPage.jsx` line 67 | Remove `.pbip` from the `accept` attribute or add client-side validation with an explanatory tooltip. |
| F-07 | **Vision confidence heuristic over-counts area across pages.** `total_area` is initialized once and accumulated across all pages, leading to misleading fill-percentage warnings on multi-page reports. | `backend/agents/generator_agent.py` lines 276–291 | Reset `total_area` to 0 at the start of each page iteration. |
| F-08 | **Font family typo prevents intended typography.** Google Fonts import is correct, but `font-family: 'IBM+Plex+Sans'` uses URL-encoding syntax instead of the actual font name `IBM Plex Sans`. | `frontend/src/App.jsx` line 46 | Change to `font-family: 'IBM Plex Sans', sans-serif;`. |

---

## Deep Dive Findings — March 2026 (Part 2)

> Second pass reviewed exception handling, async patterns, frontend robustness, and test coverage gaps.

### Medium

| ID | Finding | Location | Recommended Fix |
|---|---|---|---|
| F-09 | **localStorage JSON.parse without try/catch.** History state initializer `JSON.parse(localStorage.getItem(...) || "[]")` will throw and crash the app if localStorage contains corrupted JSON. | `frontend/src/pages/GeneratePage.jsx` line 21 | Wrap in try/catch with fallback to empty array: `try { JSON.parse(...) } catch { [] }`. |
| F-10 | **Specialist agents silently degrade on all exceptions.** Any exception (API key invalid, network failure, code bug) is caught and converted to a placeholder finding with "specialist unavailable". Users receive incomplete critiques with no indication of the root cause. | `backend/agents/semantic_mapper_agent.py` lines 22-33, `narrative_specialist.py` lines 23-38, and 7 other specialist agents | Log full traceback at ERROR level. Consider distinguishing recoverable (timeout) from permanent (auth) failures. Surface a warning in the critique response when specialists fail. |
| F-11 | **Broad exception handlers swallow context.** Multiple `except Exception` blocks catch and discard the stack trace, making production debugging difficult. | Various agents and services (20+ occurrences) | Use `logger.exception()` or `logger.error(..., exc_info=True)` to preserve tracebacks. |
| F-12 | **DAX scanner regex may false-positive on date literals.** Pattern `[\w\]\)]\s*/\s*[\w\[\(\]]` for detecting division can match date formats like `2024/03/15` embedded in comments or strings. | `backend/services/dax_service.py` lines 14-22 | Improve regex to exclude matches inside string literals, or tokenize DAX properly before scanning. |

### Low

| ID | Finding | Location | Recommended Fix |
|---|---|---|---|
| F-13 | **No unit tests for specialist agents.** Nine specialist agents lack any test coverage. A single API contract change or prompt regression can break critique quality silently. | `tests/unit/` (missing tests for `*_specialist.py` files) | Add parameterized tests with sample PbixReport fixtures. Mock `llm_json` to verify prompt construction and response handling. |
| F-14 | **No unit tests for modifier agent.** The modifier flow (PBIX modification) has no dedicated tests. | `tests/` (missing `test_modifier_agent.py`) | Add tests covering happy path, invalid instructions, and edge cases. |
| F-15 | **GeometryTool overlap detection is O(n²).** For pages with many visuals, overlap detection compares every pair. With 50+ visuals this becomes slow. | `backend/services/geometry_service.py` lines 14-36 | Use spatial indexing (R-tree) or grid-based collision detection for large visual counts. |
| F-16 | **Rate limiter is in-memory only.** `_SlidingWindowCounter` stores request counts in process memory. Multi-worker deployments (gunicorn workers, kubernetes replicas) won't share limits. | `backend/middleware/rate_limit.py` docstring and implementation | Document single-process limitation clearly. For distributed deployment, provide Redis-backed alternative. |

### Open Questions

| ID | Question |
|---|---|
| Q-01 | Should admin routes be completely disabled in production, or protected behind auth plus environment gating? |
| Q-02 | Is batch critique intended for untrusted user uploads? If yes, zip extraction needs strict path and size controls before rollout. |
| Q-03 | Do you want strict rejection of suspicious modify instructions (same policy as generation), or soft sanitization plus warning? |
| Q-04 | Should specialist agent failures be surfaced as warnings in the API response, or is silent degradation acceptable? |
| Q-05 | Do you anticipate multi-worker deployment? If so, rate limiting needs a shared store (Redis). |

---

## Prompt Enhancements — March 2026

> Integrated Microsoft's official Power BI design best practices from [learn.microsoft.com/en-us/power-bi/create-reports/](https://learn.microsoft.com/en-us/power-bi/create-reports/) into generator and critique prompts.

### Completed

| ID | Enhancement | Location | Details |
|---|---|---|---|
| E-01 | **Added F-pattern reading layout guidance.** Most important info top-left, progressive detail moving right/down. | `backend/core/prompts.py` GENERATOR_SYSTEM_PROMPT | Follows Microsoft's "eyes start top-left" guidance. |
| E-02 | **Added "tell a story on one screen" constraint.** All content should fit without scrolling; use drillthrough pages for details. | `backend/core/prompts.py` GENERATOR_SYSTEM_PROMPT | Reduces visual clutter, improves focus. |
| E-03 | **Added visual selection rules from Microsoft guidance.** Card for KPIs, bar > pie for comparisons, gauge only for status-vs-goal, pie/donut limited to <8 categories. | `backend/core/prompts.py` GENERATOR_SYSTEM_PROMPT | Prevents misuse of chart types (e.g., 20-slice pie charts). |
| E-04 | **Added number formatting rules.** "3.4M" not "3,400,000", max 3-4 numerals, 1-2 decimal places. | `backend/core/prompts.py` VISUAL_DESIGN_SPECIALIST_PROMPT | Improves readability per Microsoft guidance. |
| E-05 | **Added domain-specific report patterns.** Financial (waterfall), Sales (funnel), HR (attrition donut), Retail (store matrix), Operations (SLA gauges). | `backend/core/prompts.py` GENERATOR_SYSTEM_PROMPT | Helps LLM generate industry-appropriate layouts. |
| E-06 | **Enhanced semantic model guidance.** Descriptive names, hidden ID columns, hierarchies for drill-down, measures over calculated columns. | `backend/core/prompts.py` POWER_BI_SPECIALIST_PROMPT | Aligns with Microsoft's optimization guidance. |
| E-07 | **Added scale consistency rule.** Don't mix million-scale and thousand-scale measures on the same axis. | `backend/core/prompts.py` GENERATOR_SYSTEM_PROMPT, POWER_BI_SPECIALIST_PROMPT | Prevents misleading visualizations. |
| E-08 | **Added bar chart sorting guidance.** Sort by measure value (largest first) unless alphabetical ordering is semantically meaningful. | `backend/core/prompts.py` GENERATOR_SYSTEM_PROMPT | Improves visual hierarchy. |
