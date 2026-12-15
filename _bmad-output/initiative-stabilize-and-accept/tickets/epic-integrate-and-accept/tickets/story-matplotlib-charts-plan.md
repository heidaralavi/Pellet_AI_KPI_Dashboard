---
title: '1.2 نمودارهای مصارف و MTTR با Matplotlib'
type: feature
ticket: 2
created: '2026-12-15'
status: draft
baseline_revision: '5e29bb35eca30776608e9aaf3cb20d40dd348f08'
route: full
route_source: auto
risk: high
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - _bmad-output/initiative-stabilize-and-accept/tickets/epic-integrate-and-accept/tickets/story-matplotlib-charts.md
  - _bmad-output/initiative-stabilize-and-accept/tickets/epic-integrate-and-accept/epic-integrate-and-accept.md
  - docs/REQUIREMENTS.md
  - docs/ARCHITECTURE.md
  - docs/DECISIONS.md
  - src/api.py
  - src/analysis.py
  - src/data_config.py
  - web/src/App.tsx
  - web/package.json
  - pyproject.toml
  - tests/test_api.py
  - tests/test_consumption_ui_api.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-04 selected-chart Matplotlib rendering; `INV-1` issued quantity means delivery; `INV-2` do not guess ambiguous/unmatched references; `INV-3` every Web UI chart uses Matplotlib; `INV-4` Excel sources remain unchanged.

**Problem:** The current overview MTTR trend and factory/area consumption ranking charts are drawn by browser CSS, so the UI does not meet the Matplotlib requirement. The selected chart must remain faithful to the API's domain result, Jalali range, and units.

**Approach:** Add read-only API routes that render the existing MTTR and consumption service payloads as PNG with Matplotlib, then point the current UI chart surfaces at those images. Preserve the domain services and validate image response, filter behavior, empty/error paths, and source-file immutability.

## Boundaries & Constraints

**Always:** `INV-1` label `IssuedQty` as issued/delivered, not actual consumption or installation; `INV-2` never invent an area/material mapping; `INV-3` render every Web UI chart via Matplotlib; `INV-4` do not modify any source workbook. Preserve current Jalali calendar mapping, inclusive range, quantity grouping by unit, formulas, and RTL.

**Never:** Add chart download behavior, interactive plot editing, new KPI formulas, MCP chart tools, changes to workbook sources, or an independent browser automation framework. The selected file-export format is PNG served directly by API with `image/png`; endpoint inputs use existing chart filters, never caller-provided file paths or executable markup.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E01-REQ-04, INV-3 | MTTR trend chart | Valid selected equipment and Jalali year/month range | API returns non-empty PNG rendered by Matplotlib from matching MTTR monthly-trend data | Invalid range/service failure returns controlled HTTP error |
| E01-REQ-04, INV-3 | Factory and area ranking charts | Valid inclusive Jalali start/end; area chart has a selected, linked area | API returns PNG with matching ranked rows, title, Jalali range, quantity and unit labels | Unsupported/missing area is rejected or returns documented empty state; no guessed mapping |
| E01-REQ-04 | PNG contract | Any successful chart response | HTTP status is 200, media type is `image/png`, bytes start with PNG signature | Rendering exception does not leak stack trace or return partial image |
| E01-REQ-04 | Empty chart data | Valid filters yield empty/no rows | API reports no chart or UI shows an explicit empty state; no broken image is shown | Prior chart cannot be presented as current |
| E01-REQ-04 | Invalid input | Malformed Jalali range, reversed endpoints, unsupported scope/parameters, path-like values | API rejects input with controlled client error | No filesystem path is accepted, no path is read, no HTML/markup executes |
| E01-REQ-04, INV-3 | UI uses endpoint image | Overview and consumption chart modes | UI image source uses matching endpoint and current filters; accessible title/alt identifies chart and scope | Failed image request shows clear error/empty fallback, not stale image |
| INV-1, INV-2, INV-4 | Read-only semantics | Fixture and configured real snapshot; material chart generation | Issue quantities remain delivered semantics; ambiguous locations stay unmapped; Excel SHA-256 hashes remain identical | Fail on semantic drift, guessed join, or source mutation |

</frozen-after-approval>

## Code Map

- `src/analysis.py:calculate_mttr` supplies monthly trend by Jalali month from the existing MTTR scope and completed/downtime rules; reuse its result, do not recalculate the KPI in the adapter.
- `src/analysis.py:top_materials_by_area_for_factory` and `top_issued_materials_by_area` return ranked material records. Preserve grouping by part and unit and existing `IssuedQty` semantics.
- `src/api.py:/api/overview`, `/api/equipment/{serial_number}/analysis`, and `/api/consumption` are read-only adapters. Add the narrow chart routes here; validate route parameters and map domain errors using current FastAPI error conventions.
- `src/data_config.py:DEFAULT_DATA_CONFIG` exposes the configured workbook paths; tests can hash those files before/after without writing them.
- `web/src/App.tsx:App` currently renders MTTR trend as `.chart-area` CSS bars; `ConsumptionView` renders factory/area rankings as `.consumption-chart` CSS bars. Keep report headings/filter state and replace plot visualization with endpoint `<img>` sources keyed to the active filter.
- `web/package.json` defines `build` and `lint`; no browser-test dependency/harness is installed. Use a narrow source/component assertion if repository conventions permit; do not add Playwright under the agreed boundary.
- `pyproject.toml` holds runtime dependencies; add Matplotlib there. Use the noninteractive Agg renderer for deterministic headless PNG generation.
- `tests/test_api.py` exercises FastAPI routes and adapter error mapping; `tests/test_consumption_ui_api.py` has isolated workbook fixtures, real-snapshot marker, and file-hash checks. Extend these for chart bytes, MIME, filter mapping, empty/error states and no writes.

## Tasks & Acceptance

**Execution:**
- [ ] `pyproject.toml` and `uv.lock` — add Matplotlib runtime dependency and lock resolution — make PNG rendering available in local/service environments.
- [ ] `src/api.py` — add bounded read-only PNG endpoints for MTTR trend and factory/area consumption rankings, reusing existing analysis payloads and converting failures to controlled HTTP responses — avoid duplicated business calculations.
- [ ] `tests/test_api.py` and `tests/test_consumption_ui_api.py` — add fixture tests for valid PNG signature/MIME/filter correspondence, invalid/empty/error behavior, and unchanged configured workbook hashes — prove API boundaries and invariants.
- [ ] `web/src/App.tsx` — replace CSS bar plots in overview and factory/area consumption with filter-keyed API image sources and accessible labels; clear stale charts and show empty/error fallback — ensure UI reflects active selections.
- [ ] `tests/` — add separately selectable real-snapshot smoke checks for MTTR, factory and an eligible area; compare workbook hashes before/after — verify real-data rendering without making fixture tests depend on snapshot data.
- [ ] `README.md` — document the Matplotlib PNG endpoint behavior and the separate fixture/snapshot smoke commands — keep run and verification instructions reproducible.

**Acceptance Criteria:**
- E01-REQ-04: WHEN supported chart data is requested, the API shall return a non-empty Matplotlib PNG for the same selected filters.
- E01-REQ-04: WHEN PNG rendering succeeds, the API shall set `image/png` and the UI shall reference the matching chart endpoint for MTTR, factory, or area.
- E01-REQ-04: IF a valid range returns no chart rows, the API/UI shall show a documented empty state without a broken or stale image.
- E01-REQ-04: IF filters are invalid or rendering fails, the API shall return a controlled error and the UI shall not retain a previous chart.
- E01-REQ-04: IF the chart request includes unsupported or path-like input, the API shall reject it without reading a caller-selected path.
- INV-1, INV-2, INV-4: WHEN fixture and snapshot acceptance checks run, quantity meaning/reference handling shall remain unchanged and source workbook hashes shall match before and after.
- INV-3: WHEN existing Web UI chart surfaces render, each shall use a Matplotlib PNG response rather than a browser-drawn plot.

## Verification

**Commands:**
- `uv run pytest -q tests/test_api.py tests/test_consumption_ui_api.py -m 'not real_snapshot'` — expected: deterministic chart API/image and source hash tests pass.
- `uv run pytest -q -m real_snapshot tests` — expected: configured snapshot smoke renders MTTR, factory and eligible area charts and preserves workbook hashes, or explicitly skips with a missing prerequisite.
- `cd web && npm run build && npm run lint` — expected: TypeScript/Vite build and lint pass.
- `uv run pytest -q` — expected: full Python suite passes.

**Manual checks:** Start API and Vite per README; inspect MTTR plus factory and area images in browser DevTools, confirm each request returns PNG for the active filter and all rendered chart elements point to API URLs.

## Implementation Notes


## Plan Change Log


## Review Triage Log


## Design Notes

- Reuse domain output, not formulas: MTTR image data comes from `calculate_mttr(...)["monthly_trend"]`; factory/area bars come from existing top-issued result records.
- Use an API PNG endpoint with tightly enumerated chart kind/scope and existing date/filter parameters. Configure Matplotlib's noninteractive Agg backend before pyplot initialization, render to in-memory bytes, close each figure after use, and never accept output paths from requests.
- Preserve unit boundaries: never aggregate ranking records across differing units; show units beside quantities. Area remains resolved through existing data service, with no guessed aliases.
- Use the response image as the single chart view; keep filter/title context and alt text in React. When query keys change, hide old image immediately; on empty/error, render text state instead.
- Smoke test uses configured workbook locations and identifiers selected from existing lists; skip explicitly when source files or an eligible area are absent, and hash all referenced source workbooks before and after.

## Verification Appendix

- Dependency installation/lock — `uv sync`; expected Matplotlib imports under headless backend.
- If source-level tests assert React markup without a browser, keep assertions limited to endpoint URL, `alt`, and chart-key behavior; do not claim those are end-to-end browser rendering tests.
