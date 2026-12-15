---
title: '1.1 پذیرش جریان نمای کلی و مصارف در مرورگر'
type: feature
ticket: 1
created: '2026-12-15'
status: built
baseline_revision: '348b32c542ecc0afbcb493ec48ba08fe6707487c'
route: full
route_source: auto
risk: high
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - README.md
  - docs/REQUIREMENTS.md
  - docs/ARCHITECTURE.md
  - web/src/App.tsx
  - src/api.py
  - src/analysis.py
  - tests/test_consumption_ui_api.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-01 overview and consumption scopes; E01-REQ-02 empty and error handling; E01-REQ-03 separate fixture and real-snapshot acceptance; E01-REQ-06 read-only Excel inputs; INV-1 issued quantity semantics; INV-2 no guessed reference mapping; INV-4 source files remain unchanged.

**Problem:** The acceptance path for the existing overview and four consumption levels is not proven end-to-end in the browser. Failures and empty responses must not leave old results looking current, while deterministic fixtures and a real snapshot smoke check need separate evidence.

**Approach:** Preserve existing domain/API contracts and validate/fix the smallest cross-layer gaps in the browser flow. Add deterministic acceptance tests and a separately selectable real-snapshot smoke test that records source hashes without making external snapshot availability a fixture-test prerequisite.

## Boundaries & Constraints

**Always:** INV-1 — present `IssuedQty` as issued/delivered, not actual consumption or installation; INV-2 — never guess ambiguous/unmatched area or material references; INV-4 — all Excel workbooks stay read-only.

**Never:** Implement Matplotlib charts (Story 1.2), change material formulas or Jalali-calendar semantics, modify Excel sources, create new KPI definitions, or broaden MCP contracts.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E01-REQ-01 | Overview and each consumption level | Valid Jalali range and scope-specific filters, fixture data | Browser shows the summary/table/chart for the selected scope and only its matching results | Invalid range is rejected visibly; no unrelated result is presented |
| E01-REQ-02 | Empty response | Valid request with no matching rows | Empty state is visible and previous result is cleared | No stale rows or chart remain as if current |
| E01-REQ-02 | API failure | Request returns an HTTP error or network failure | Actionable error state is visible | Clear the affected prior result |
| E01-REQ-03 | Deterministic fixture | Isolated workbook fixture and controlled API responses | Repeatable checks cover overview and all four consumption levels | Fixture suite remains runnable without production snapshot files |
| E01-REQ-03 | Real snapshot smoke | Configured real workbook snapshot, separate marker/command | Browser/API path runs separately and reports the snapshot result | Missing real data is an explicit skip/prerequisite, never fake success |
| E01-REQ-06 | Read-only API/MCP execution | Hash configured Excel inputs before and after read calls | Every source hash is unchanged | Fail if any source changes |
| INV-1 | Issued quantity label | Consumption response with issued values | UI labels values as issued/delivered and disclaims actual use/installation | Do not relabel as consumption or installed |
| INV-2 | Ambiguous/missing reference | Fixture with unmatched/ambiguous mapping | No guessed area/material assignment is shown | Report/handle as unmatched per existing contract |

</frozen-after-approval>

## Code Map

- `web/src/App.tsx` — overview/filter data, consumption selectors/results, error/loading state; `ConsumptionView` renders four scopes. Consumption fetch errors clear results; incomplete scope/range returns early and can leave stale content.
- `src/api.py` — `/api/overview`, `/api/consumption`, `/api/work-orders`, and filter endpoints; adapter translates domain errors.
- `src/analysis.py` — shared read-only `summarize_area_work_orders`, `summarize_consumption_scope`, and `list_work_orders` domain functions.
- `tests/test_consumption_ui_api.py` — isolated workbook fixture helper and consumption/picker API tests.
- `tests/test_api.py` — overview endpoint and API error translation tests.
- `README.md` — local UI/API/MCP run commands; update for added acceptance commands only.
- `web/package.json` — frontend `build` and `lint` scripts.

## Tasks & Acceptance

**Execution:**
- [x] `web/src/App.tsx` — clear displayed consumption results whenever scope/filter selection becomes incomplete or a new query starts; ensure empty/error responses cannot present old results as current.
- [x] `tests/test_consumption_ui_api.py` — extend isolated workbooks to cover factory, area, equipment and work-order responses, inclusive dates, and unchanged source hashes.
- [x] `tests/test_api.py` — verify overview success, empty behavior and error translation using deterministic mocks/fixtures.
- [x] `tests/` — add separately selectable real-snapshot smoke acceptance covering overview and all four consumption scopes with source hashes; keep missing data an explicit skip/prerequisite.
- [x] `README.md` — document local startup and separate fixture/snapshot verification commands.

**Acceptance Criteria:**
- E01-REQ-01: WHEN valid Jalali filters and a supported scope are selected, the browser shall show only the corresponding overview or factory/area/equipment/work-order result.
- E01-REQ-02: IF the selected request returns no data, the browser shall show an empty state and shall not show a prior result as current.
- E01-REQ-02: IF the selected request fails, the browser shall show an error and shall clear the affected prior result.
- E01-REQ-03: WHEN fixture acceptance runs, the overview and four scopes shall be verified without requiring real snapshot files.
- E01-REQ-03: WHEN the real-snapshot smoke runs, its result shall be reported separately from fixture acceptance.
- E01-REQ-06: WHEN read-only acceptance calls run, configured Excel source hashes shall be identical before and after.
- INV-1: WHEN issued quantities appear in the browser, labels shall identify issued/delivered quantity and shall not claim actual use or installation.
- INV-2: IF an area or material reference is ambiguous or unmatched, acceptance shall show no guessed mapping.

## Verification

**Commands:**
- `uv run pytest -q tests/test_api.py tests/test_consumption_ui_api.py` — focused deterministic API/fixture acceptance passes.
- `uv run pytest -q -m real_snapshot tests` — separately selected snapshot checks pass when configured or explicitly skip with the missing-data reason.
- `cd web && npm run build && npm run lint` — typecheck, build and lint pass.
- `uv run pytest -q` — full Python suite passes.

**Manual checks:** Run API and Vite as documented; in a browser verify all four scopes, empty/error transitions, RTL labels, and that filter changes never leave stale results presented as current.

## Implementation Notes

- Consumption UI clears the previous result at each relevant query/filter transition and displays invalid Jalali-range feedback immediately; errors and empty payloads cannot retain a previous result.
- Deterministic API fixtures cover the four consumption scopes on inclusive boundary dates and verify SHA-256 hashes for every configured workbook before/after calls. Overview success/empty and domain-error translation are asserted.
- `real_snapshot` smoke is separately selectable and exercises overview plus four scope endpoints; it skips explicitly for missing workbooks or unavailable selectable identifiers. README lists both commands and optional date variables.
- Targeted checks executed: `uv run pytest -q tests/test_api.py tests/test_consumption_ui_api.py -m 'not real_snapshot'` (29 passed, 1 deselected); `uv run pytest -q -m real_snapshot tests` (1 passed); in `web/`, `npm run build` and `npm run lint` succeeded without warnings. Full suite: `uv run pytest -q` (64 passed).

