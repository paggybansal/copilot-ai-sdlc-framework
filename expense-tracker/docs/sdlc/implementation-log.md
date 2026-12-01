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

## IMP-SC-001 — Create minimal local app entrypoint
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Added minimal local startup module: `expense-tracker/src/expense_tracker/main.py`.
- Implemented deterministic defaults with override support:
  - default host: `127.0.0.1`
  - default port: `8000`
  - overrides: `--host`, `--port`, `EXPENSE_TRACKER_HOST`, `EXPENSE_TRACKER_PORT`
- Added fail-fast startup validation for invalid/empty host and invalid port values with clear actionable error text and non-zero exits.
- Added minimal local HTTP server runtime with startup banner and `/health` endpoint to confirm process reachability.
- Added focused tests for startup configuration parsing and bind-failure non-zero behavior: `expense-tracker/tests/test_local_entrypoint.py`.

### Verification evidence
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest expense-tracker\tests\test_local_entrypoint.py -v`
- Result: PASS (`5 tests`)
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest discover -s expense-tracker\tests -v`
- Result: PASS (`32 tests`)
- Command (startup success): `$env:PYTHONPATH='expense-tracker\src'; python -m expense_tracker.main --host 127.0.0.1 --port 8012`
- Result: PASS (startup output: `Expense Tracker local app listening on http://127.0.0.1:8012`)
- Command (reachability check while running): `Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8012/health' -TimeoutSec 5`
- Result: PASS (`STATUS=200`, `BODY=ok`)
- Command (invalid-config failure): `$env:PYTHONPATH='expense-tracker\src'; python -m expense_tracker.main --port invalid`
- Result: PASS (stderr shows actionable config error; process exited with code `2`)

### Acceptance mapping evidence (scoped)
- AC-SC-001: documented entrypoint command starts local app process with deterministic host/port defaults.
- NFR-SC-001: implementation remains composition-only startup foundation with no business-flow behavior changes.
- NFR-SC-003: startup supports deterministic defaults plus explicit env/CLI overrides.

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T14:15:04.122+05:30`
- Acceptance Source: Human gate event (SC-LOCAL-RUN-001)
- Exact Acceptance Statement: `"I accept IMP-SC-001"`
- Decision Recorded: IMP-SC-001 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

## IMP-SC-002 — Wire existing app routes into local server startup
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Updated `expense_tracker.main` startup composition to wire existing approved expense handlers into the local HTTP server.
- Added local route dispatching for:
  - `GET /expenses/new` (existing add-expense form handler),
  - `POST /expenses/new` (existing validation + transactional create flow handler),
  - `GET /expenses` (existing user-scoped list handler),
  - `GET /health` (existing health probe).
- Kept startup scope minimal/composition-only by reusing existing `expense_tracker.web.expenses` handlers and existing persistence schema setup; no changes made to approved add-expense business contracts.
- Added focused local-entrypoint tests proving route wiring and POST flow integration.

### Verification evidence
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest expense-tracker\tests\test_local_entrypoint.py -v`
- Result: PASS (`7 tests`)
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest expense-tracker\tests\test_expense_routes.py -v`
- Result: PASS (`9 tests`) — focused regression for approved add-expense route contracts.
- Command: `New-Item -ItemType Directory -Force -Path 'expense-tracker\docs\sdlc\evidence' | Out-Null; $env:PYTHONPATH='expense-tracker\src'; $stdout='expense-tracker\docs\sdlc\evidence\imp-sc-002-startup.log'; $stderr='expense-tracker\docs\sdlc\evidence\imp-sc-002-startup.err'; if (Test-Path $stdout) { Remove-Item $stdout -Force }; if (Test-Path $stderr) { Remove-Item $stderr -Force }; $proc = Start-Process python -ArgumentList '-m','expense_tracker.main','--host','127.0.0.1','--port','8013' -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr; $response = $null; for ($i=0; $i -lt 20; $i++) { Start-Sleep -Milliseconds 250; try { $response = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8013/expenses/new' -TimeoutSec 2; break } catch { if ($proc.HasExited) { break } } }; if ($null -eq $response) { Write-Output 'HTTP_CHECK=FAILED' } else { Write-Output ('HTTP_STATUS=' + [string]$response.StatusCode); Write-Output ('HTTP_BODY_HAS_ADD_EXPENSE=' + [string]($response.Content -like '*Add Expense*')) }; if (-not $proc.HasExited) { Stop-Process -Id $proc.Id }; Wait-Process -Id $proc.Id -ErrorAction SilentlyContinue; if (Test-Path $stdout) { Get-Content $stdout } ; if (Test-Path $stderr) { Get-Content $stderr }`
- Result: PASS (`HTTP_STATUS=200`, `HTTP_BODY_HAS_ADD_EXPENSE=True`, startup log contains `Expense Tracker local app listening on http://127.0.0.1:8013`)

### Acceptance mapping evidence (scoped)
- AC-SC-002: verified existing expense endpoint reachability on running local process (`GET /expenses/new` returned `200`).
- AC-SC-003: approved add-expense behavior regression checks remained passing (`test_expense_routes.py`).
- FR-SC-002 / NFR-SC-001: route wiring implemented by composing existing handlers only in startup layer; no behavior-contract changes in route/service/validation modules.

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T14:22:13.314+05:30`
- Acceptance Source: Human gate event (SC-LOCAL-RUN-001)
- Exact Acceptance Statement: `"I accept IMP-SC-002"`
- Decision Recorded: IMP-SC-002 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

## IMP-SC-003 — Add explicit local run instructions
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Added app-local run documentation: `expense-tracker/README.md`.
- Documented one copy-paste runnable startup command from repository root.
- Documented deterministic startup defaults (`127.0.0.1:8000`) and explicit override methods (`EXPENSE_TRACKER_HOST`, `EXPENSE_TRACKER_PORT`, `--host`, `--port`) including precedence note that CLI args override env values.
- Added startup troubleshooting mappings for common failures:
  - empty host validation failure,
  - invalid port value/range validation failure,
  - socket bind failure (port already in use / unavailable).

### Verification evidence
- Command: `New-Item -ItemType Directory -Force -Path 'expense-tracker\docs\sdlc\evidence' | Out-Null; $env:PYTHONPATH='expense-tracker\src'; $stdout='expense-tracker\docs\sdlc\evidence\imp-sc-003-startup.log'; $stderr='expense-tracker\docs\sdlc\evidence\imp-sc-003-startup.err'; if (Test-Path $stdout) { Remove-Item $stdout -Force }; if (Test-Path $stderr) { Remove-Item $stderr -Force }; $proc = Start-Process python -ArgumentList '-m','expense_tracker.main' -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr; $response = $null; for ($i=0; $i -lt 20; $i++) { Start-Sleep -Milliseconds 250; try { $response = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 2; break } catch { if ($proc.HasExited) { break } } }; if ($null -eq $response) { Write-Output 'HTTP_CHECK=FAILED' } else { Write-Output ('HTTP_STATUS=' + [string]$response.StatusCode); Write-Output ('HTTP_BODY=' + $response.Content) }; if (-not $proc.HasExited) { Stop-Process -Id $proc.Id }; Wait-Process -Id $proc.Id -ErrorAction SilentlyContinue; if (Test-Path $stdout) { Get-Content $stdout } ; if (Test-Path $stderr) { Get-Content $stderr }`
- Result: PASS (`HTTP_STATUS=200`, `HTTP_BODY=ok`, startup log contains `Expense Tracker local app listening on http://127.0.0.1:8000`)

### Acceptance mapping evidence (scoped)
- AC-SC-004 / FR-SC-003: `expense-tracker/README.md` now provides sufficient local run instructions with one copy-paste command plus defaults and override examples.
- AC-SC-005 / FR-SC-004: troubleshooting section maps startup failure messages to clear corrective actions.
- NFR-SC-002 / NFR-SC-003: docs are local-run focused with deterministic defaults and standard local override inputs.

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T14:27:21.815+05:30`
- Acceptance Source: Human gate event (SC-LOCAL-RUN-001)
- Exact Acceptance Statement: `"I accept IMP-SC-003"`
- Decision Recorded: IMP-SC-003 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

## IMP-SC-004 — Capture scoped local run evidence bundle
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01

### Summary of changes
- Captured scoped evidence bundle for local runnability and non-regression intent using exact command transcripts and outputs.
- Persisted startup stdout/stderr evidence files for repeatable audit:
  - `expense-tracker/docs/sdlc/evidence/imp-sc-004-startup.log`
  - `expense-tracker/docs/sdlc/evidence/imp-sc-004-startup.err`

### Verification evidence
- Command: `New-Item -ItemType Directory -Force -Path 'expense-tracker\docs\sdlc\evidence' | Out-Null; $env:PYTHONPATH='expense-tracker\src'; $stdout='expense-tracker\docs\sdlc\evidence\imp-sc-004-startup.log'; $stderr='expense-tracker\docs\sdlc\evidence\imp-sc-004-startup.err'; if (Test-Path $stdout) { Remove-Item $stdout -Force }; if (Test-Path $stderr) { Remove-Item $stderr -Force }; $ts = Get-Date -Format o; $proc = Start-Process python -ArgumentList '-m','expense_tracker.main','--host','127.0.0.1','--port','8014' -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr; $response = $null; for ($i=0; $i -lt 24; $i++) { Start-Sleep -Milliseconds 250; try { $response = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8014/expenses/new' -TimeoutSec 2; break } catch { if ($proc.HasExited) { break } } }; Write-Output ('TIMESTAMP=' + $ts); if ($null -eq $response) { Write-Output 'HTTP_CHECK=FAILED' } else { Write-Output ('HTTP_STATUS=' + [string]$response.StatusCode); Write-Output ('HTTP_BODY_HAS_ADD_EXPENSE=' + [string]($response.Content -like '*Add Expense*')) }; if (-not $proc.HasExited) { Stop-Process -Id $proc.Id }; Wait-Process -Id $proc.Id -ErrorAction SilentlyContinue; if (Test-Path $stdout) { Write-Output '---STDOUT---'; Get-Content $stdout }; if (Test-Path $stderr) { $errContent = Get-Content $stderr; if ($errContent) { Write-Output '---STDERR---'; $errContent } }`
- Result: PASS (`TIMESTAMP=2026-12-01T14:29:57.7106847+05:30`, `HTTP_STATUS=200`, `HTTP_BODY_HAS_ADD_EXPENSE=True`, startup log contains `Expense Tracker local app listening on http://127.0.0.1:8014`).
- Command (focused regression): `$env:PYTHONPATH='expense-tracker\src'; python -m unittest expense-tracker\tests\test_expense_routes.py -v`
- Result: PASS (`Ran 9 tests in 0.007s`, `OK`).
- Command (invalid-config failure path): `$env:PYTHONPATH='expense-tracker\src'; $ts = Get-Date -Format o; $output = python -m expense_tracker.main --port invalid 2>&1; $exitCode = $LASTEXITCODE; Write-Output ('TIMESTAMP=' + $ts); $output | ForEach-Object { $_ }; Write-Output ('EXIT_CODE=' + [string]$exitCode); if ($exitCode -eq 0) { exit 1 }`
- Result: PASS (`TIMESTAMP=2026-12-01T14:30:43.2717494+05:30`, stderr includes `Invalid startup configuration: port must be an integer between 1 and 65535. Set --port or EXPENSE_TRACKER_PORT.`, `EXIT_CODE=2`).

### Acceptance mapping evidence (scoped)
- AC-SC-001: startup command executed successfully and printed listening banner.
- AC-SC-002: endpoint reachability proven against running process (`GET /expenses/new` returned `200` and rendered Add Expense page content).
- AC-SC-003: focused regression suite for approved add-expense behavior remained passing (`test_expense_routes.py`).
- AC-SC-005: failure-path startup check produced clear actionable error text with non-zero exit code (`2`).

### Human acceptance evidence
- Gate Event Timestamp: `2026-12-01T14:34:16.931+05:30`
- Acceptance Source: Human gate event (SC-LOCAL-RUN-001)
- Exact Acceptance Statement: `"I accept IMP-SC-004"`
- Decision Recorded: IMP-SC-004 accepted; status moved to **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

## SC-LOCAL-RUN-001 Rework — CR-002 thread-safe local runtime DB usage
- Task IDs: `IMP-SC-002`, `IMP-SC-004`
- Status: **ACCEPTED — DONE**
- Timestamp: 2026-12-01T14:40:18.302+05:30

### Summary of changes
- Updated local runtime server type in `expense-tracker/src/expense_tracker/main.py` from `ThreadingHTTPServer` to `HTTPServer`.
- This keeps SQLite usage single-threaded for the shared local runtime connection, removing cross-thread `sqlite3.ProgrammingError` during live `POST /expenses/new`.
- Added focused regression test in `expense-tracker/tests/test_local_entrypoint.py`:
  - `test_run_local_server_uses_non_threaded_http_server`
  - Confirms local runtime boot path uses non-threaded HTTP server behavior.

### Verification evidence
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest expense-tracker\tests\test_local_entrypoint.py -v`
- Result: PASS (`Ran 8 tests in 0.015s`, `OK`).
- Command: `$env:PYTHONPATH='expense-tracker\src'; python -m unittest expense-tracker\tests\test_expense_routes.py -v`
- Result: PASS (`Ran 9 tests in 0.015s`, `OK`).
- Command (live local runtime POST flow): `New-Item -ItemType Directory -Force -Path 'expense-tracker\docs\sdlc\evidence' | Out-Null; $env:PYTHONPATH='expense-tracker\src'; $stdout='expense-tracker\docs\sdlc\evidence\cr-002-rework-startup.log'; $stderr='expense-tracker\docs\sdlc\evidence\cr-002-rework-startup.err'; if (Test-Path $stdout) { Remove-Item $stdout -Force }; if (Test-Path $stderr) { Remove-Item $stderr -Force }; $proc = Start-Process python -ArgumentList '-m','expense_tracker.main','--host','127.0.0.1','--port','8016' -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr; $health=$null; for ($i=0; $i -lt 30; $i++) { Start-Sleep -Milliseconds 250; try { $health = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8016/health' -TimeoutSec 2; break } catch { if ($proc.HasExited) { break } } }; $post=$null; $list=$null; if ($null -ne $health) { $body='amount=225.40&category=Food&date=2026-01-16&description=ThreadSafeCheck'; $post = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8016/expenses/new' -Method Post -Body $body -ContentType 'application/x-www-form-urlencoded' -MaximumRedirection 0 -ErrorAction SilentlyContinue; $list = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8016/expenses' -TimeoutSec 5 }; if (-not $proc.HasExited) { Stop-Process -Id $proc.Id }; Wait-Process -Id $proc.Id -ErrorAction SilentlyContinue; if ($null -eq $health) { Write-Output 'HEALTH_CHECK=FAILED' } else { Write-Output ('HEALTH_STATUS=' + [string]$health.StatusCode) }; if ($null -ne $post) { Write-Output ('POST_STATUS=' + [string]$post.StatusCode); Write-Output ('POST_LOCATION=' + [string]$post.Headers.Location) } else { Write-Output 'POST_STATUS=FAILED' }; if ($null -ne $list) { Write-Output ('LIST_STATUS=' + [string]$list.StatusCode); Write-Output ('LIST_HAS_NEW_EXPENSE=' + [string]($list.Content -like '*225.4 | Food | 2026-01-16 | ThreadSafeCheck*')) } else { Write-Output 'LIST_STATUS=FAILED' }; if (Test-Path $stdout) { Write-Output '---STDOUT---'; Get-Content $stdout }; if (Test-Path $stderr) { $err=Get-Content $stderr; if ($err) { Write-Output '---STDERR---'; $err } }`
- Result: PASS (`HEALTH_STATUS=200`, `POST_STATUS=302`, `POST_LOCATION=/expenses`, `LIST_STATUS=200`, `LIST_HAS_NEW_EXPENSE=True`, startup log contains `Expense Tracker local app listening on http://127.0.0.1:8016`).

### Blocker resolution evidence (CR-002)
- Before rework, the server dispatched DB requests on request threads while reusing a main-thread SQLite connection.
- After rework, request handling stays on the server thread with the same connection, preventing cross-thread connection access.
- Live POST (`/expenses/new`) and follow-up GET (`/expenses`) now execute successfully under local runtime without `sqlite3.ProgrammingError`.

### Human acceptance evidence (CR-002 rework)
- Gate Event Timestamp: `2026-12-01T14:45:32.302+05:30`
- Acceptance Source: Human gate event (SC-LOCAL-RUN-001)
- Exact Acceptance Statement: `"I accept CR-002 rework for IMP-SC-002 and IMP-SC-004"`
- Decision Recorded: CR-002 rework accepted; statuses for `IMP-SC-002` and `IMP-SC-004` confirmed as **ACCEPTED — DONE**.
- Recorded By: implementation-engineer

