# Expense Tracker App — Implementation Plan (CODEMIECAP-9)

## Artifact Metadata
- Application: Expense Tracker App
- Application Root: `expense-tracker`
- SDLC Artifact Directory: `expense-tracker/docs/sdlc/`
- Source/Story: `CODEMIECAP-9`
- Inputs:
  - `expense-tracker/docs/sdlc/requirements.md` (**APPROVED**)
  - `expense-tracker/docs/sdlc/architecture.md` (**APPROVED**)
  - `expense-tracker/docs/sdlc/design-review.md` (**PASS WITH MINOR CHANGES**)
- Plan Owner: implementation-planner
- Plan Status: **APPROVED**
- Last Updated: 2026-12-01

## Planning Notes
- This plan covers only add-expense scope from CODEMIECAP-9.
- Design-review finding DR-001 (persistence boundary category integrity) is incorporated in IMP-001.
- Design-review observation DR-002 (repeatable NFR-004 measurement) is incorporated in IMP-007.
- Independent lifecycle stages (Code Review, Final Verification) are intentionally excluded from implementation tasks.

## Dependency Graph
- `IMP-001` (no deps)
- `IMP-002` (no deps)
- `IMP-004` depends on `IMP-001`, `IMP-002`
- `IMP-003` depends on `IMP-002`, `IMP-004`
- `IMP-005` depends on `IMP-001`, `IMP-004`
- `IMP-006` depends on `IMP-001`, `IMP-002`, `IMP-003`, `IMP-004`, `IMP-005`
- `IMP-007` depends on `IMP-003`, `IMP-005`

## Task Breakdown

### IMP-001 — Enforce expense persistence invariants
- **Objective:** Implement DB/model-level invariants for expense storage: decimal amount, user linkage, category integrity, date field, nullable normalized description, and list-order support index.
- **Traceability:** FR-006, FR-008, FR-009, FR-010, NFR-002, NFR-007, AC-005, AC-007, AC-008, AC-011; DR-001.
- **Dependencies:** None.
- **Priority:** P1.
- **Readiness:** **READY**.
- **Execution Status:** ACCEPTED — DONE.
- **Scope:** Expense schema/model/repository write boundary; migration(s) and constraints/checks.
- **Acceptance checks:**
  1. Amount persistence type is decimal/fixed-point (not float).
  2. Category whitelist is enforced at persistence boundary (constraint or equivalent single write-path invariant).
  3. `user_id` is mandatory and queryable for scoping.
  4. Ordering support exists for newest-first list retrieval (e.g., created_at index pattern).
- **Evidence expectations:** Migration/model diff, repository contract evidence, and local test output proving invariant enforcement.
- **Risks:** Constraint rollout mismatch with existing data; migration compatibility issues.

#### Acceptance Record
- Gate Event Timestamp: `2026-12-01T13:02:44.797+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-001"`
- Recorded By: implementation-engineer

### IMP-002 — Implement expense input validation and normalization
- **Objective:** Build server-side validator/normalizer for required fields, amount semantics, category whitelist, server-authoritative date window, and description normalization rules.
- **Traceability:** FR-004, FR-005, FR-006, FR-007, FR-008, FR-009, FR-012; AC-003, AC-004, AC-005, AC-006, AC-007, AC-011, AC-012.
- **Dependencies:** None.
- **Priority:** P1.
- **Readiness:** **READY**.
- **Execution Status:** ACCEPTED — DONE.
- **Scope:** Validation service/utilities; error mapping constants/messages.
- **Acceptance checks:**
  1. Exact required-field and validation messages are emitted per requirements.
  2. Amount parsing rejects non-numeric/<=0 and >2 decimal places.
  3. Date comparison uses server UTC date authority.
  4. Description is trimmed, length-limited (255), and normalized to `NULL` when empty.
- **Evidence expectations:** Unit test output for positive/negative/boundary paths and message exactness.
- **Risks:** Date boundary defects near UTC day transitions; inconsistent decimal quantization.

#### Acceptance Record
- Gate Event Timestamp: `2026-12-01T13:06:53.847+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-002"`
- Recorded By: implementation-engineer

### IMP-004 — Implement transactional expense creation service
- **Objective:** Implement service-level orchestration to create exactly one user-scoped expense record in an atomic transaction and map persistence failures to safe user feedback.
- **Traceability:** FR-003, FR-010, FR-011; AC-002, AC-008, AC-009; NFR-007.
- **Dependencies:** IMP-001, IMP-002.
- **Priority:** P1.
- **Readiness:** **READY**.
- **Execution Status:** ACCEPTED — DONE.
- **Scope:** Application service + transaction boundary + failure mapping/logging contract.
- **Acceptance checks:**
  1. Valid payload creates one record bound to authenticated user.
  2. Simulated DB failure rolls back fully with no partial row.
  3. User-facing message on save failure is exactly `Could not save expense. Please try again`.
  4. Internal error detail is not leaked to UI.
- **Evidence expectations:** Integration/service tests showing commit and rollback behavior, plus sanitized error response assertions.
- **Risks:** Partial write paths if transaction scope is incorrectly placed.

#### Acceptance Record
- Gate Event Timestamp: `2026-12-01T13:11:24.637+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-004"`
- Recorded By: implementation-engineer

### IMP-003 — Implement authenticated add-expense GET/POST route flow
- **Objective:** Implement `/expenses/new` controller flow with auth gate behavior, form rendering, value preservation on validation errors, success redirect, and flash messaging.
- **Traceability:** FR-001, FR-002, FR-003, FR-004; AC-001, AC-002, AC-003, AC-010.
- **Dependencies:** IMP-002, IMP-004.
- **Priority:** P1.
- **Readiness:** **READY**.
- **Execution Status:** ACCEPTED — DONE.
- **Scope:** Route handlers, form template wiring, flash/redirect handling.
- **Acceptance checks:**
  1. Authenticated GET renders required controls with default date.
  2. Unauthenticated GET/POST redirect `302` to `/login?next=/expenses/new` with flash `Please log in to continue`.
  3. Invalid POST re-renders form with field errors and entered value retention.
  4. Valid POST redirects to `/expenses` with flash `Expense added successfully`.
- **Evidence expectations:** Route/integration test output and response assertions for redirects/flashes/form-state retention.
- **Risks:** Divergent GET vs POST auth handling; incomplete form state retention.

#### Acceptance Record
- Gate Event Timestamp: `2026-12-01T13:15:41.067+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-003"`
- Recorded By: implementation-engineer

### IMP-005 — Enforce user-scoped expense access and list ordering
- **Objective:** Ensure expense retrieval/list access is strictly user-scoped and list displays newest expense first after creation.
- **Traceability:** FR-003, FR-010, AC-002, AC-008, NFR-007.
- **Dependencies:** IMP-001, IMP-004.
- **Priority:** P1.
- **Readiness:** **READY**.
- **Execution Status:** ACCEPTED — DONE.
- **Scope:** Repository query filters, ownership checks, `/expenses` retrieval behavior.
- **Acceptance checks:**
  1. `/expenses` lists only authenticated user data.
  2. Cross-user guessed-ID/object access attempts are blocked.
  3. Newly created expense appears first in list ordering.
- **Evidence expectations:** Integration tests with multi-user fixtures proving scoping and ordering.
- **Risks:** Missing ownership filter in one read path.

#### Acceptance Record
- Gate Event Timestamp: `2026-12-01T13:20:18.138+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-005"`
- Recorded By: implementation-engineer

### IMP-006 — Build automated test coverage for add-expense story
- **Objective:** Implement complete automated test set across unit, route, and integration layers for AC-001..AC-012 and key NFR constraints.
- **Traceability:** AC-001..AC-012, NFR-005, NFR-006.
- **Dependencies:** IMP-001, IMP-002, IMP-003, IMP-004, IMP-005.
- **Priority:** P1.
- **Readiness:** **READY**.
- **Execution Status:** ACCEPTED — DONE.
- **Scope:** Tests only; no external DB/API reliance.
- **Acceptance checks:**
  1. Tests cover success path, all validation failures, unauth redirects, rollback safety, and cross-user blocking.
  2. Story-affected line coverage meets/exceeds 85%.
  3. Test execution uses local/in-memory/ephemeral resources only.
- **Evidence expectations:** Test run logs, coverage report summary, and mapping table from ACs to test cases.
- **Risks:** Flaky tests from time/date dependence if UTC clock not controlled.

#### Acceptance Record
- Gate Event Timestamp: `2026-12-01T13:26:12.536+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-006"`
- Recorded By: implementation-engineer

### IMP-007 — Capture repeatable performance evidence for add-expense page
- **Objective:** Implement a repeatable local measurement method and evidence format for NFR-004 (<2s add-expense page load target).
- **Traceability:** NFR-004; DR-002.
- **Dependencies:** IMP-003, IMP-005.
- **Priority:** P2.
- **Readiness:** **READY**.
- **Execution Status:** ACCEPTED — DONE.
- **Scope:** Test/benchmark harness or scripted measurement integrated into implementation evidence workflow.
- **Acceptance checks:**
  1. Measurement method is deterministic and documented in implementation evidence.
  2. At least one representative local run demonstrates page load under 2s threshold.
  3. Output artifact clearly states timestamp, environment, metric, and pass/fail.
- **Evidence expectations:** Captured benchmark/test output and implementation-log entry with reproducible command/steps.
- **Risks:** Environment variability causing noisy measurements.

#### Acceptance Record
- Gate Event Timestamp: `2026-12-01T13:30:43.593+05:30`
- Acceptance Source: Human gate event (CODEMIECAP-9)
- Exact Acceptance Statement: `"I accept IMP-007"`
- Recorded By: implementation-engineer

## Readiness Summary
- **DONE (Accepted):** IMP-001, IMP-002, IMP-003, IMP-004, IMP-005, IMP-006, IMP-007
- **READY:** None
- **IMPLEMENTED — PENDING HUMAN ACCEPTANCE:** None
- **BLOCKED:** None

## Dependency Integrity Check
- No circular dependencies identified.
- All BLOCKED tasks have explicit unmet prerequisites.
- All READY tasks have no prerequisite dependencies.

## Human Gate
Implementation plan approval received from human gate.

### Approval Evidence (Auditable)
- Gate Event Timestamp: `2026-12-01T12:57:37.806+05:30`
- Approval Source: Human gate event (CODEMIECAP-9)
- Exact Approval Statement: `"I approve implementation plan for CODEMIECAP-9"`
- Recorded By: implementation-planner

**Current Stage Outcome:** IMPLEMENTATION PLAN APPROVED — **READY FOR IMPLEMENTATION HANDOFF**.
