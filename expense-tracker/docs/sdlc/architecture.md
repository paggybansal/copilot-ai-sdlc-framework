# Expense Tracker App - Architecture (CODEMIECAP-9)

## Artifact Metadata
- Application: Expense Tracker App
- Application Root: `expense-tracker`
- SDLC Artifact Directory: `expense-tracker/docs/sdlc/`
- Source Reference: `CODEMIECAP-9`
- Requirements Baseline: `expense-tracker/docs/sdlc/requirements.md` (APPROVED)
- Architecture Status: **APPROVED (Base: CODEMIECAP-9) / APPROVED (Scoped: SC-LOCAL-RUN-001)**
- Last Updated: 2026-12-01

## 1) Scope and Architecture Drivers
This architecture covers only the add-expense workflow defined in CODEMIECAP-9.

### In-scope drivers
- Authenticated expense creation flow on `/expenses/new`.
- Strict validation and exact user-facing error/success messages.
- User-scoped persistence and cross-user isolation.
- Transaction-safe failure handling with no DB internals leaked.
- Python 3.11+ runtime and decimal money handling.

### Constraints from approved requirements
- Fixed INR-only amount semantics; no currency field/conversion.
- Server-side date authority for future/past validation.
- Category must be from approved whitelist.
- Description normalization rules are mandatory.
- Tests must run without external DB/APIs and target >=85% line coverage.

## 2) Assumptions and Requirement-Gap Check
No material requirement gap was found in the approved baseline.

Non-material implementation assumptions (do not change product behavior):
- Existing app can support server-rendered form + redirect/flash flow.
- Existing auth/session layer can provide current user identity and login redirect.

## 3) Architecture Options and Tradeoffs
### Option A - Route-centric implementation (minimal layering)
- Pros: fastest to implement.
- Cons: validation/auth/persistence logic can become coupled and harder to test thoroughly.

### Option B - Layered slice for expenses (**Selected**)
- Presentation route/controller + validation service + repository + transaction boundary.
- Pros: clear enforcement points for auth/data isolation, easier unit + integration testing, safer error handling.
- Cons: slightly more structure/boilerplate.

Selected because it best satisfies NFR-006/NFR-007 and AC-008/AC-009 with low ambiguity.

## 4) Target Stack (Requirement-aligned)
- Language/runtime: Python 3.11+ (NFR-001).
- Web layer: existing application web framework (route handlers, redirects, flash/session).
- Persistence: relational DB access through app data-access layer.
- Numeric type: decimal/fixed-point (NFR-002), never float for amount.
- Testing: local/in-memory or ephemeral test DB only; no external APIs/DB (NFR-006).

## 5) Components and Responsibilities
1. **Auth Guard**
   - Enforces authentication on GET/POST add-expense flow.
   - On unauthenticated access, returns 302 to `/login?next=/expenses/new` with flash `Please log in to continue`.
   - Discards unauthenticated POST payload.

2. **Expense Form Controller (`/expenses/new`)**
   - GET: renders form with fields and default date = server current date.
   - POST: receives input, delegates to validator, persists via service/repository when valid.
   - Returns field-level errors and preserves entered values when invalid.

3. **Expense Validation Service**
   - Validates required fields.
   - Amount numeric, >0, max 2 decimal places.
   - Date not future and not older than 10 years from server UTC date.
   - Category whitelist validation.
   - Description trim/max-length/plain-text handling.

4. **Expense Application Service**
   - Applies normalization + orchestration.
   - Creates exactly one expense linked to authenticated user.
   - Executes creation in transaction boundary.

5. **Expense Repository (Data Access Layer)**
   - Inserts expense rows using parameterized queries/ORM-safe calls.
   - Enforces user-scoped access patterns for expense retrieval/list display.

6. **Expense List Controller (`/expenses`)**
   - Displays authenticated user expenses only.
   - Sort order places newest added expense first.

7. **Error/Flash Handling Component**
   - Maps validation errors to field-level messages.
   - Maps persistence failures to generic message `Could not save expense. Please try again`.
   - Prevents SQL/DB internals from reaching UI.

## 6) Data Model Shape
Primary entity: **Expense**
- `id` (primary key)
- `user_id` (foreign key to users; mandatory)
- `amount` (DECIMAL/NUMERIC with scale 2, precision sized by app standard)
- `category` (enum-like constrained text from whitelist)
- `expense_date` (date-only)
- `description` (nullable text, max 255 chars after trim)
- `created_at` (timestamp for ordering; server generated)

### Data normalization rules
- Description: trim leading/trailing whitespace.
- If description becomes empty string after trim, store NULL.
- Preserve printable Unicode content; output escaping handled in view rendering.

## 7) Request/Data Flows
### GET `/expenses/new`
1. Auth guard checks session.
2. If unauthenticated -> redirect to `/login?next=/expenses/new` + flash.
3. If authenticated -> render add-expense form with default date set from server date.

### POST `/expenses/new`
1. Auth guard checks session.
2. If unauthenticated -> same redirect/flash; do not persist/replay submitted values.
3. Validate input via validation service.
4. If invalid -> return form with field errors and preserved user-entered values.
5. If valid -> open transaction, create one user-linked expense, commit.
6. Redirect to `/expenses` with flash `Expense added successfully`.
7. `/expenses` list query returns user-scoped data ordered newest-first.

### Persistence failure path
- On DB/persistence exception: rollback transaction, log internal details server-side only, show `Could not save expense. Please try again`, no partial record.

## 8) Validation Boundaries
Validation is server-authoritative and executed before persistence.

- **Amount**
  - Required.
  - Parse to Decimal.
  - Must be > 0 else `Enter a valid amount greater than zero`.
  - Max 2 decimal places else `Amount can have at most 2 decimal places`.
- **Category**
  - Required.
  - Must be one of: Food, Transport, Utilities, Entertainment, Health, Other.
  - Otherwise `Select a valid category`.
- **Date**
  - Required date-only value.
  - Compare against server UTC current date.
  - Future date error: `Expense date cannot be in the future`.
  - Older than 10 years error: `Date is too far in the past`.
- **Description**
  - Optional.
  - Trim whitespace, max 255 chars.
  - Store null if empty after trim.

## 9) Security and Privacy Boundaries
- Authentication required for GET/POST add-expense flow.
- User identity from trusted server session/auth context only.
- Data-access methods always filter by `user_id` (NFR-007).
- Expense ownership checks prevent direct-object cross-user access attempts.
- Parameterized DB operations prevent injection.
- Escape description on render to maintain XSS safety (NFR-003).
- Generic user-facing persistence errors; internal exception details only in logs.

## 10) Error Handling and Observability
- Validation errors: deterministic per-field responses with required exact messages.
- Business/persistence errors: generic flash message; no internals leaked.
- Logging: structured server logs for exception class/context without sensitive payload dumps.
- Recommended counters (implementation-time): validation-failure count, create-success count, create-failure count.

## 11) Performance and Reliability
- Route flow must satisfy local page-load target under 2s (NFR-004).
- Keep add-expense transaction short (single insert + commit).
- Use DB index/supporting access pattern on `(user_id, created_at)` for list ordering efficiency.
- Failure rollback guarantees atomicity for AC-009.

## 12) Accessibility
- Form controls must have explicit labels and associated validation messages.
- Error messaging should be exposed in an accessible manner (field association and summary region as supported by existing UI pattern).
- Keyboard-only submit path must remain functional.

## 13) Testability Strategy Constraints
Testing must remain local and deterministic:
- No external DB/API dependencies (NFR-006).
- Coverage target >=85% line coverage for story-affected code (NFR-005).

Minimum test layers:
1. **Unit tests**
   - Amount/date/category/description validator behavior and exact messages.
   - Description normalization and Decimal parsing edge cases.
2. **Route/controller tests**
   - Auth redirects and flash message for unauthenticated GET/POST.
   - Successful authenticated create + redirect + success flash.
   - Invalid submission retains values + field errors.
3. **Repository/integration tests (local test DB)**
   - Decimal persistence (non-float behavior).
   - Transaction rollback on simulated DB error.
   - User-scoped access and cross-user blocking.

## 14) Deployment and Configuration Considerations
- No new external service dependency introduced by this story.
- Ensure runtime uses Python 3.11+.
- Ensure DB schema supports decimal amount and nullable description constraints.
- Ensure app/server timezone handling for UTC-date validation is consistent.

## 15) ADR Summary
### ADR-001: Use layered expense-creation slice
- Decision: Separate route/controller, validator, service, repository.
- Rationale: Improves safety and testability for strict AC/NFR behavior.

### ADR-002: Use Decimal/fixed-point for amount
- Decision: Parse/store as Decimal/NUMERIC, never float.
- Rationale: Required by NFR-002 and AC-005.

### ADR-003: Server-authoritative date validation
- Decision: Date comparisons use server UTC current date.
- Rationale: Required by Q-004 and AC-006.

### ADR-004: Enforce user scoping in data-access layer
- Decision: Ownership checks and list filtering at repository/query layer.
- Rationale: Required by FR-010 and NFR-007.

## 16) Risks and Mitigations
1. **Risk:** Decimal handling inconsistencies between app and DB.
   - **Mitigation:** Explicit Decimal quantization/validation tests and DB type assertions.
2. **Risk:** Timezone/date boundary defects near UTC day transitions.
   - **Mitigation:** UTC-based validation utility + boundary tests around midnight/date windows.
3. **Risk:** Auth redirect behavior diverges between GET and POST.
   - **Mitigation:** Route tests for both methods with exact redirect/flash assertions.
4. **Risk:** Missing ownership filter in a retrieval path.
   - **Mitigation:** Repository contract tests explicitly attempting cross-user access.

## 17) FR / NFR / AC Traceability
| Requirement | Architecture Realization |
|---|---|
| FR-001, AC-001 | Expense Form Controller GET flow + render contract with required fields/default date. |
| FR-002, AC-010 | Auth Guard for GET/POST with exact redirect and flash behavior. |
| FR-003, AC-002 | Expense Application Service create transaction + redirect `/expenses` + success flash + list ordering. |
| FR-004, AC-003 | Validation Service required-field checks + form re-render with preserved values/errors. |
| FR-005, AC-004 | Amount validation rule and exact invalid amount message. |
| FR-006, AC-005, NFR-002 | Decimal-only parse/store + <=2 decimal validation. |
| FR-007, AC-006 | UTC server-date window validation (future and >10 years past). |
| FR-008, AC-007 | Category whitelist enforcement and exact error message. |
| FR-009, AC-011, NFR-003 | Description trim/max/null normalization + escaped output boundary. |
| FR-010, AC-008, NFR-007 | Repository-level user-scoping and ownership checks. |
| FR-011, AC-009 | Transaction rollback + generic failure response + internal-only diagnostics. |
| FR-012, AC-012 | INR-only semantics; no currency field/conversion in model/UI/API. |
| NFR-001 | Python 3.11+ runtime constraint in stack/deployment. |
| NFR-004 | Performance budget and lightweight transaction/query design. |
| NFR-005, NFR-006 | Local deterministic testing strategy and coverage target constraints. |

## 18) Architecture Approval Record (Human Gate)
- Approval Gate: Architecture Approval
- Approval Status: **APPROVED**
- Approved By: Human gate event (explicit)
- Approval Evidence: `"I approve architecture for CODEMIECAP-9"`
- Approval Timestamp: `2026-12-01T12:55:23.400+05:30`

## 19) Handoff Readiness
Architecture is approved and ready for Implementation Planning.

**Current Stage Outcome:** ARCHITECTURE APPROVED — proceed to Implementation Planning.

---

## 20) Scoped Architecture Addendum — SC-LOCAL-RUN-001 (Minimal Local Entrypoint)

### 20.1 Scope and State
- Scoped Change ID: `SC-LOCAL-RUN-001`
- Requirements Source: `expense-tracker/docs/sdlc/requirements.md` (scoped FR-SC/NFR-SC/AC-SC set)
- Scoped Architecture State: **APPROVED**
- Approval State: **APPROVED** (explicit human gate approval recorded)

### 20.2 Scoped Drivers and Constraints
- Add the smallest possible runnable application entrypoint for local developer execution.
- Reuse existing expense routes/handlers without changing approved business behavior.
- Document one clear local run command and local defaults.
- Fail fast on startup misconfiguration with actionable error output and non-zero exit.
- Keep scope local-only; no production deployment guarantees introduced.

### 20.3 Entrypoint Approach (Selected)
1. Add one dedicated startup module inside `expense-tracker/src/` (for example `main.py` or equivalent framework-native app runner file).
2. Entrypoint bootstraps the existing web app object and mounts already-implemented routes.
3. Use deterministic local defaults:
   - Host default: `127.0.0.1`
   - Port default: `8000`
   - Overrides from standard inputs (environment variables and/or command arguments).
4. Keep startup code thin (composition only): no new domain logic, no new product policy behavior.

Rationale: satisfies FR-SC-001/002/003 with minimal surface area and lowest regression risk.

### 20.4 Runtime Flow
1. Developer runs documented command.
2. Entrypoint reads local config inputs and validates them.
3. Entrypoint initializes app + route registration.
4. If initialization succeeds, local server starts and listens on configured host/port.
5. Existing routes (including expense flow endpoints) are reachable through the running process.
6. If initialization fails, startup aborts immediately with clear error output and non-zero exit.

### 20.5 Dependencies and Configuration
- Runtime dependency set remains current application stack (Python 3.11+ and existing web framework/tooling).
- No new external service dependency required for startup.
- Local run instruction must be added to repository docs used by developers (README and/or app-local run section).
- Required runtime inputs must be explicitly named in run docs, including defaults and override examples.

### 20.6 Startup Error Handling
- Validate startup configuration before binding server (port type/range, required app settings as applicable).
- On failure:
  - print concise actionable message (what is wrong + how to fix),
  - return non-zero process exit,
  - avoid stacktrace-only failure as sole signal for expected configuration errors.
- Unexpected exceptions may still be logged for debugging, but user-facing startup error text remains clear.

### 20.7 Non-Regression Design Guardrails
- Preserve all previously approved CODEMIECAP-9 behavior unchanged (validation/auth/messages/user-scoping).
- Entrypoint must only expose existing routes; no functional expansion.
- Keep authentication and data isolation enforcement in existing layers.
- Validate scoped change with focused checks:
  - app starts from documented command,
  - at least one existing expense endpoint reachable,
  - existing acceptance-intent behaviors remain intact.

### 20.8 Scoped Traceability (FR-SC / NFR-SC / AC-SC)
| Scoped Requirement | Architecture Realization |
|---|---|
| FR-SC-001 | Single minimal startup module under `expense-tracker/src/` providing runnable app entrypoint. |
| FR-SC-002 | Entrypoint composes existing app/routes without domain-behavior changes. |
| FR-SC-003 | Documented local run command + defaults/overrides in repository docs. |
| FR-SC-004 | Startup preflight validation + actionable error output + non-zero exit on failure. |
| NFR-SC-001 | Thin composition-only entrypoint; no new product features. |
| NFR-SC-002 | Local-run objective only; no production runtime commitments added. |
| NFR-SC-003 | Deterministic host/port defaults with standard override inputs. |
| AC-SC-001 | Documented command starts local app with dependencies installed. |
| AC-SC-002 | Existing expense endpoint reachable after startup. |
| AC-SC-003 | Prior approved behavior preserved (non-regression checks required). |
| AC-SC-004 | Run instructions present and sufficient without code inspection. |
| AC-SC-005 | Invalid startup conditions fail fast with clear errors. |

### 20.9 Scoped Architecture Approval Record (Human Gate)
- Scoped Approval Gate: Architecture Approval (`SC-LOCAL-RUN-001`)
- Scoped Approval Status: **APPROVED**
- Approved By: Human gate event (explicit)
- Scoped Approval Evidence: `"I approve scoped architecture SC-LOCAL-RUN-001"`
- Scoped Approval Timestamp: `2026-12-01T14:06:19.052+05:30`
