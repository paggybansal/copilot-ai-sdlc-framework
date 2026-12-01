# Expense Tracker App — Implementation Log

## IMP-001 — Enforce expense persistence invariants
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Added expense persistence module with schema invariants:
  - `amount DECIMAL` with fixed-point check (`round(amount, 2)`).
  - `category` DB `CHECK` constraint for approved whitelist.
  - mandatory `user_id` (`NOT NULL`).
  - `expense_date DATE NOT NULL` with date validity check.
  - nullable normalized `description` handling (`"" -> NULL` after trim).
  - list-order index `idx_expenses_user_created_desc` on `(user_id, created_at DESC)`.
- Added repository helpers for insert and user-scoped newest-first retrieval.
- Added focused unit tests covering decimal persistence declaration, category whitelist enforcement, mandatory user_id scoping, and newest-first index-backed ordering behavior.

### Verification evidence
- Command: `python -m unittest discover -s expense-tracker\tests -v`
- Result: PASS (`4 tests`)
- Key assertions exercised:
  - schema declares `DECIMAL` amount type and stores `Decimal` values.
  - invalid category violates DB constraint.
  - null `user_id` violates DB constraint and user-scoped retrieval works.
  - `(user_id, created_at DESC)` index exists and retrieval order is newest-first.

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T13:02:44.797+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-001"`
- Decision Recorded: IMP-001 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

## IMP-002 — Implement expense input validation and normalization
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Added a dedicated expense validation module:
  - required-field checks for amount, category, and date with deterministic message constants.
  - amount parsing/validation using `Decimal` (`> 0`, non-numeric rejection, max 2 decimal places).
  - server-authoritative UTC date-window validation (future-date reject, older-than-10-years reject).
  - description normalization (trim, empty-to-`None`, max length 255).
- Added validation package exports for downstream service/controller integration.
- Added focused unit tests covering required messages, amount semantics, category whitelist, UTC date boundary rules, and description normalization limits.

### Verification evidence
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest discover -s expense-tracker\tests -v`
- Result: PASS (`9 tests`)
- Key assertions exercised:
  - required-field messages for amount/category/date are exact and field-scoped.
  - amount rejects non-numeric, zero/negative, and values with more than 2 decimals.
  - date checks use server UTC basis for future and 10-year past boundary logic.
  - description trims whitespace, normalizes empty values to `None`, and rejects length >255.

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T13:06:53.847+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-002"`
- Decision Recorded: IMP-002 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

## IMP-004 — Implement transactional expense creation service
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Added transactional expense creation application service:
  - starts explicit transaction, performs exactly one insert for validated payload, and commits on success.
  - binds created expense to authenticated `user_id` at service boundary.
  - on persistence errors, rolls back and returns exact safe user message: `Could not save expense. Please try again`.
  - internal exception details are logged server-side only and are not included in returned user message.
- Added service package exports for downstream route/controller integration.
- Updated persistence insert helper to support transaction participation (`auto_commit=False`) so service-level atomicity is preserved.
- Added focused service tests for success and simulated DB failure rollback behavior.

### Verification evidence
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest discover -s expense-tracker\tests -v`
- Result: PASS (`11 tests`)
- Key assertions exercised:
  - valid payload creates exactly one stored row scoped to the provided authenticated `user_id`.
  - simulated DB failure after insert attempt triggers rollback and leaves table row count at `0`.
  - returned failure message is exactly `Could not save expense. Please try again`.
  - returned user message does not leak DB internal detail text.

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T13:11:24.637+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-004"`
- Decision Recorded: IMP-004 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

## IMP-003 — Implement authenticated add-expense GET/POST route flow
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Added web route/controller module for add-expense flow:
  - authenticated GET handler for `/expenses/new` with required form controls and server-UTC default date.
  - auth gate behavior for unauthenticated GET/POST returning `302` to `/login?next=/expenses/new` with flash `Please log in to continue`.
  - authenticated POST validation path that re-renders form with field errors and entered value retention.
  - successful POST path that delegates to transactional create service, then redirects to `/expenses` with flash `Expense added successfully`.
- Added web package exports for route handlers and route-level flash constants.
- Added focused route-flow tests for authenticated render, unauthenticated redirects/flashes, invalid-post retention/errors, and valid-post success redirect.

### Verification evidence
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest expense-tracker\tests\test_expense_routes.py -v`
- Result: PASS (`4 tests`)
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest discover -s expense-tracker\tests -v`
- Result: PASS (`15 tests`)
- Key assertions exercised:
  - authenticated GET includes amount/category/date/description controls and default UTC date value.
  - unauthenticated GET and POST both return `302` to `/login?next=/expenses/new` with exact flash message.
  - invalid POST returns form with field-level validation messages and retained entered values.
  - valid POST returns `302` to `/expenses` with exact success flash message.

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T13:15:41.067+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-003"`
- Decision Recorded: IMP-003 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

## IMP-005 — Enforce user-scoped expense access and list ordering
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Added repository-level direct object lookup `get_expense_for_user(...)` scoped by both `expense_id` and `user_id` to block cross-user guessed-ID access at data-access boundary.
- Added `/expenses` list route handler behavior (`handle_expenses_list_get`) that retrieves expenses only for authenticated `user_id` and renders newest-first data from user-scoped repository query.
- Added object detail retrieval behavior (`handle_expense_detail_get`) that returns not-found for non-owned/unknown IDs, preventing cross-user direct-object reads.
- Exported new route constants/handlers from `expense_tracker.web` package surface.
- Added focused tests proving list scoping/newest-first ordering and cross-user guessed-ID blocking, plus repository-level ownership filtering for direct-object lookup.

### Verification evidence
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest discover -s expense-tracker\tests -v`
- Result: PASS (`18 tests`)
- Key assertions exercised:
  - `/expenses` list body contains only authenticated user's rows and excludes another user's row.
  - list output ordering is newest-first (newer entry appears before older entry).
  - guessed cross-user `expense_id` access returns blocked/not-found response.
  - direct repository object lookup returns `None` when `user_id` does not own the requested expense.

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T13:20:18.138+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-005"`
- Decision Recorded: IMP-005 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

## IMP-006 — Build automated test coverage for add-expense story
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Expanded automated test coverage across unit, route, and integration layers for add-expense story behavior:
  - Validation tests now cover invalid date format, leap-year 10-year boundary fallback, and INR-only scope behavior (currency input ignored).
  - Service tests now cover invalid pre-validation guard (`ValueError`) and unexpected exception rollback branch.
  - Route tests now cover no-currency form contract, persistence-failure re-render with exact safe message, unauthenticated list/detail redirects, and authenticated expense-detail success path.
  - Persistence tests now enforce INR-only schema scope by asserting no `currency` column exists.
- Added AC/NFR traceability evidence through explicit test-case mapping and measured line coverage.

### Verification evidence
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m coverage erase; python -m coverage run --source expense-tracker\src\expense_tracker -m unittest discover -s expense-tracker\tests -v; python -m coverage report -m`
- Result: PASS (`27 tests`, `TOTAL 100%` line coverage for `expense-tracker/src/expense_tracker`)
- Key assertions exercised:
  - Success path create + redirect + success flash + newest-first ordering (AC-002).
  - Required-field, amount, precision, date-window, category, description validation failures/messages (AC-003..AC-007, AC-011).
  - Unauthenticated GET/POST/list/detail redirects with exact login flash (AC-010).
  - Transaction rollback safety and sanitized persistence failure messaging (AC-009).
  - Cross-user guessed-ID blocking and user-scoped data access (AC-008).
  - INR-only scope (no currency field/control/column; currency conversion not introduced) (AC-012).

### AC/NFR traceability map
| Requirement | Evidence |
|---|---|
| AC-001 | `test_expense_routes.py::test_authenticated_get_renders_required_controls_with_default_date` |
| AC-002 | `test_expense_routes.py::test_valid_post_redirects_to_expenses_with_success_flash`; `test_expense_routes.py::test_expenses_list_shows_only_authenticated_user_data_newest_first`; `test_expense_service.py::test_valid_payload_creates_one_user_scoped_record` |
| AC-003 | `test_expense_validation.py::test_required_field_messages_are_exact`; `test_expense_routes.py::test_invalid_post_rerenders_with_errors_and_retains_entered_values` |
| AC-004 | `test_expense_validation.py::test_amount_must_be_numeric_positive_and_with_at_most_two_decimals` |
| AC-005 | `test_expense_validation.py::test_amount_must_be_numeric_positive_and_with_at_most_two_decimals`; `test_expense_persistence.py::test_amount_column_is_decimal_and_persists_without_float` |
| AC-006 | `test_expense_validation.py::test_date_window_uses_server_utc_authority`; `test_expense_validation.py::test_invalid_date_format_returns_date_required_message`; `test_expense_validation.py::test_oldest_allowed_date_handles_leap_day` |
| AC-007 | `test_expense_validation.py::test_category_must_be_whitelisted`; `test_expense_persistence.py::test_category_whitelist_is_enforced_by_database_constraint` |
| AC-008 | `test_expense_routes.py::test_cross_user_guessed_expense_id_access_is_blocked`; `test_expense_persistence.py::test_direct_object_lookup_is_user_scoped` |
| AC-009 | `test_expense_service.py::test_database_failure_rolls_back_without_partial_row_and_returns_safe_message`; `test_expense_service.py::test_unexpected_error_rolls_back_and_returns_safe_message`; `test_expense_routes.py::test_persistence_failure_rerenders_with_generic_flash_without_leaking_details` |
| AC-010 | `test_expense_routes.py::test_unauthenticated_get_and_post_redirect_to_login_with_flash`; `test_expense_routes.py::test_unauthenticated_list_and_detail_redirect_to_login` |
| AC-011 | `test_expense_validation.py::test_description_is_trimmed_length_limited_and_empty_normalizes_to_none` |
| AC-012 | `test_expense_routes.py::test_authenticated_get_renders_required_controls_with_default_date`; `test_expense_validation.py::test_currency_field_is_ignored_for_inr_only_story_scope`; `test_expense_persistence.py::test_schema_has_no_currency_column_for_inr_only_scope` |
| NFR-005 | Coverage run reports `TOTAL 100%` for story-affected modules (>=85% target). |
| NFR-006 | All tests execute against local Python process + SQLite `:memory:` created by `create_connection()`; no external DB/API used. |

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T13:26:12.536+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-006"`
- Decision Recorded: IMP-006 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

## IMP-007 — Capture repeatable performance evidence for add-expense page
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Added deterministic local measurement harness: `expense-tracker/scripts/measure_add_expense_page_load.py`.
- Harness measures authenticated add-expense GET (`/expenses/new`) using:
  - fixed warmup (`200` iterations),
  - fixed timed samples (`7`) and fixed per-sample iterations (`1000`),
  - monotonic high-resolution clock (`time.perf_counter_ns`),
  - garbage collection disabled only during timed windows.
- Harness writes a machine-readable evidence artifact to `expense-tracker/docs/sdlc/evidence/imp-007-add-expense-page-load.json` containing timestamp, environment, metric values, threshold, and pass/fail.

### Verification evidence
- Command: `python expense-tracker\scripts\measure_add_expense_page_load.py`
- Result: PASS (`p95=0.000013s`, threshold `<2.0s`)
- Output artifact: `expense-tracker/docs/sdlc/evidence/imp-007-add-expense-page-load.json`
- Artifact highlights:
  - `timestamp_utc`: `2026-12-01T07:58:10.660088+00:00`
  - `environment`: Windows 11 / CPython 3.14.2 / Intel64
  - `metric.name`: `add_expense_page_load_seconds`
  - `metric.p95_seconds`: `1.2623499999999999e-05`
  - `result.status`: `PASS`

### Regression safety check
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest expense-tracker\tests\test_expense_routes.py -v`
- Result: PASS (`9 tests`)

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T13:30:43.593+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-007"`
- Decision Recorded: IMP-007 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

