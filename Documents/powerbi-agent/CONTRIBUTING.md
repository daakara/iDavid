# Contributing to Power BI Visual Agent

First off, thank you for considering contributing! This document outlines the architectural principles and development standards for this project to ensure we maintain a high-quality, scalable, and maintainable codebase. Adhering to these guidelines helps us manage technical debt effectively.

## Architectural Principles

The backend is built on FastAPI and designed to be fully asynchronous. All contributions must respect this principle to ensure the application remains responsive and non-blocking.

1.  **Embrace Asynchronicity:**
    *   **NO BLOCKING I/O:** All I/O-bound operations (file access, network calls, subprocess execution) in `async` functions **MUST** be performed asynchronously.
    *   For file system operations (e.g., reading/writing), use `asyncio.to_thread` to move the blocking call to a separate thread (e.g., `await asyncio.to_thread(path.read_text)`).
    *   For external process calls (like `pbi-tools`), use `await asyncio.create_subprocess_exec`.
    *   Synchronous third-party SDKs (like the `anthropic` library) **MUST** be wrapped in `await asyncio.to_thread(sdk_function)`. Our `llm_service` provides a `_with_retry` helper for this pattern.

2.  **Stateless Services:**
    *   Agents and services should be stateless. This allows them to be used as singletons and scales better horizontally. Avoid storing request-specific state in class instances.

## API Design Standards

A clean, consistent API is crucial for our frontend and any future external consumers.

1.  **API Versioning:**
    *   All API endpoints **MUST** be versioned. All current routes are prefixed with `/api/v1`.
    *   When introducing a breaking change, a new version (e.g., `/api/v2`) must be created. Do not modify existing versioned endpoints in a backward-incompatible way.

2.  **Consistent Response Models:**
    *   All API responses **MUST** be structured using Pydantic models defined in `backend/models/schemas.py`.
    *   Do not return raw dictionaries. Use Pydantic models to ensure a consistent, validated contract.
    *   For errors, raise a typed `AppError` subclass from `backend/core/exceptions.py`. The global exception handler will convert this into a standard JSON error response.

## Configuration Management

To support different environments (development, production), we follow a strict configuration-as-code approach.

1.  **No Hardcoded Values:**
    *   There should be **NO** hardcoded configuration values (e.g., model names, file paths, API keys) directly in the code.
    *   All configuration **MUST** be added to the `Settings` class in `backend/core/config.py`.
    *   These settings are loaded from environment variables and the `.env` file. Access them via the `settings` singleton (e.g., `from backend.core.config import settings`).

2.  **Environment Variables:**
    *   When adding a new setting, also add it to `.env.example` with a descriptive comment and a sensible default.
    *   Do **NOT** commit your `.env` file.

## Testing Requirements

Code is not complete until it is tested.

1.  **Unit Tests are Mandatory:**
    *   Every new feature or bug fix **MUST** be accompanied by unit tests.
    *   Use `pytest` and `pytest-asyncio` for asynchronous code.
    *   Mock external dependencies (LLM APIs, file system) where appropriate using `unittest.mock`.

2.  **Integration Tests:**
    *   For significant changes, consider adding integration tests that verify the flow through multiple components (e.g., API route -> Agent -> Service).

## Code Style and Quality

1.  **Formatting:**
    *   All Python code is formatted using **`black`**. Before committing, run `black .` to ensure your code matches the project style.
2.  **Linting:**
    *   We use `ruff` for linting. Run `ruff check .` to identify potential issues.
3.  **Type Hinting:**
    *   All functions and methods **MUST** have full type hints. This is not optional.

## V2 Generative Agent Patterns

When implementing new generative capabilities (DAX, M, Layout, Documentation):

1.  **Statelessness:** Agents must be stateless and async-first.
2.  **Pydantic Models:** Always use `response_model` in `llm_json` to ensure structured, validated output.
3.  **Error Recovery:** Implement neutral fallback logic (e.g., returning empty lists or original specs) if the LLM fails.
4.  **Documentation:** Every generative pass MUST be accompanied by a `DataDictionaryEntry` explaining the "Business Value" of the change.
5.  **Deterministic Hybrid:** Before calling an LLM, always check if a deterministic tool (`GeometryTool`, `DAXScanner`) can solve the problem or provide high-confidence constraints.

## Common Pitfalls & Resolutions (Phase 9 Audit)

The following issues were discovered during the 2026-04-04 audit. Use this as a checklist when adding new agents or templates.

### Pitfall 1: Invalid slot types in `templates.py`

**Problem:** `LayoutSlot.types` must contain only valid `VisualType` literals (or `"any"`). Using Power BI object names like `"textbox"` or `"shape"` causes the template mapper to silently fail to fill that slot. The visual falls through to the LLM fallback path, wasting tokens.

**Rule:** Always cross-reference `LayoutSlot.types` entries against the `VisualType` `Literal` in `schemas.py` before committing.

### Pitfall 2: Missing dimension keys in `OrchestratorAgent._merge_results`

**Problem:** When adding a new specialist to the panel, the corresponding dimension key must also be added to `dimension_scores` in `_merge_results`. Omitting it causes all findings from that specialist to be silently dropped — they never appear in `DimensionResult` output.

**Rule:** After adding a specialist, grep for `dimension_scores` in `orchestrator_agent.py` and confirm the specialist's output dimension is listed. Add a unit test that asserts the dimension appears in `CritiqueResult.dimensions`.

### Pitfall 3: Assigning non-existent fields on Pydantic models

**Problem:** Pydantic v2 does not raise on attribute assignment to an undefined field by default if `model_config` allows it. `spec.theme_name = ...` silently succeeded even though `ReportSpec` only has `theme_path`.

**Rule:** Never access or assign model fields outside of the Pydantic model definition. Use `spec.model_fields` to confirm a field exists. Enable `model_config = ConfigDict(extra="forbid")` on models where this matters.

### Pitfall 4: Dead code from incomplete placeholder ellipsis (`...`)

**Problem:** Using `...` as a method body placeholder and forgetting to replace it leaves unreachable code blocks. In `LayoutTilingAgent`, the `...` inside `optimize_layout` caused the method to return early, making the entire LLM fallback block outside the method (orphaned code).

**Rule:** Never commit `...` as a method body placeholder. Use `pass` or `raise NotImplementedError("TODO: implement")`. Run `grep -rn '\.\.\.' backend/agents/` before committing.

### Pitfall 5: Instantiating an agent but never calling it

**Problem:** `QualityGateAgent` was wired into `GeneratorAgent.__init__` and `quality_gate.review()` was complete — but no code path ever called it. The QA gate silently did nothing for the entire Phase 7 and 8 release.

**Rule:** After adding a new agent to a parent's `__init__`, immediately write a call site (even if guarded behind a fast-mode flag). Add a smoke-test that asserts the method is invoked.

### Pitfall 6: Generation path parity — all input modes must call Phase 7

**Problem:** `generate_from_text` was augmented with Phase 7 agents (layout tiling, DAX, narrative) but `generate_from_data_file` and `generate_from_pbix` were not. They silently produced lower-quality output.

**Rule:** Any enhancement to one `generate_from_*` method must be applied to all four paths unless there is an explicit, documented reason to exclude a path. Check `AGENT.md §9.2` parity matrix before closing a generation PR.


### Pitfall 7: llama-cpp-python is not thread-safe — always use the asyncio Lock

**Problem:** `llama_cpp.Llama` cannot be called concurrently from multiple threads. If two `asyncio.to_thread()` calls hit the same `Llama` instance simultaneously (which asyncio will do freely), you get segfaults or corrupted output.

**Rule:** All calls to `_llamacpp_call_sync` must acquire `_llamacpp_lock` first. Never call `_get_llamacpp_llm()` outside `llamacpp_json()`. Never add a second code path that bypasses the lock.

### Pitfall 8: Parallelising coroutines that mutate shared state

**Problem:** `_populate_narrative` and `doc_agent.generate_dictionary` run in parallel via `asyncio.gather`. Both receive the same `spec` object. `_populate_narrative` mutates `spec.pages[0].visuals[n].title` after its LLM call returns. Because asyncio is cooperative (not preemptive), `doc_agent` builds its prompt before either coroutine has received an LLM response — so it reads the pre-narrative title. This is acceptable here but would be a bug if ordering mattered.

**Rule:** Before parallelising two coroutines with `asyncio.gather`, draw the dependency graph. If coroutine B reads data that coroutine A writes, they must remain sequential. Document the accepted read order in a comment above the `gather` call.

### Pitfall 9: `soak_test.py` health URL was hardcoded to port 8000

**Problem:** `worker_health` in `scripts/soak_test.py` had a hardcoded URL `http://127.0.0.1:8000/health`, ignoring the `SOAK_BASE_URL` environment variable. When the backend runs on any other port (e.g., 8001), every health check produces a `ConnectError` and the test reports 100% failure on the health endpoint — masking whether the actual backend is healthy.

**Fix applied (2026-04-05):** The health URL is now derived from `SOAK_BASE_URL`:
```python
_base_origin = BASE_URL.split("/api/")[0] if "/api/" in BASE_URL else BASE_URL.rsplit("/", 1)[0]
HEALTH_URL = f"{_base_origin}/health"
```

**Rule:** Never hardcode a port inside a test or diagnostic script. Always derive the target from a single configuration source (`SOAK_BASE_URL`, `BASE_URL`, or an env var). When adding a new endpoint to the soak worker, use `BASE_URL` or `HEALTH_URL`, not a literal string.

### Pitfall 10: Confusing port 3001 (FPL DNA) with this project's frontend

**Problem:** On this development machine, port 3001 is occupied by a separate Next.js project ("FPL DNA"). Assuming that `localhost:3001` is the Power BI Agent frontend leads to testing the wrong application and missing real frontend errors.

**Rule:** Always verify the frontend identity before testing:
```bash
curl -s http://localhost:5173 | grep '<title>'   # must be "PBI Visual Agent"
```
The Power BI Agent frontend runs on **port 5173** (Vite default). If it is not running, start it:
```bash
cd frontend && npm run dev
```
