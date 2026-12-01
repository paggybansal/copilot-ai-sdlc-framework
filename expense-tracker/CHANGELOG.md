# Changelog

All notable changes to the Expense Tracker App are documented in this file.

## [Unreleased]

### Added
- CODEMIECAP-9 add-expense feature set (authenticated add-expense flow, validation, transactional persistence, and user-scoped list/detail behavior).
- Expense domain persistence schema constraints for decimal amount precision, category whitelist enforcement, and user ownership.
- Deterministic performance evidence harness at `scripts/measure_add_expense_page_load.py` with machine-readable output under `docs/sdlc/evidence/`.
- SC-LOCAL-RUN-001 local app entrypoint (`python -m expense_tracker.main`) with deterministic host/port defaults and explicit startup validation errors.
- Expense Tracker local-run instructions in `expense-tracker/README.md` including env/CLI override behavior.

### Changed
- Strengthened route/service error handling to ensure rollback on persistence failures and safe user-facing failure messaging.

### Tests
- Added and expanded automated test suites across persistence, validation, service, and web route layers (`27` tests passing).
- Added coverage execution evidence with `100%` line coverage for `src/expense_tracker`.
- Added local entrypoint verification tests (`expense-tracker/tests/test_local_entrypoint.py`) plus scoped regression rerun evidence (`17` tests passing).
