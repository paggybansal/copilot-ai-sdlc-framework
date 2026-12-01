# Expense Tracker App — Requirements (CODEMIECAP-9)

## Artifact Metadata
- Application: Expense Tracker App
- Application Root: `expense-tracker`
- SDLC Artifact Directory: `expense-tracker/docs/sdlc/`
- Run Mode: START
- Source Type: JIRA
- Source Reference: `CODEMIECAP-9`
- Artifact Status: **APPROVED**
- Last Updated: 2026-12-01

## Provenance
Authoritative requirement inputs for this artifact:
1. Jira story `CODEMIECAP-9` (summary, description, AC1–AC9, NFR list, scope notes).
2. Human clarification answers for `Q-001` through `Q-005` (provided in this run on 2026-12-01).

## Source Facts (Condensed)
- Logged-in users can open `/expenses/new` and submit a new expense.
- Fields: amount, category, date, optional description; save action.
- Required validations for amount, category, date, and failure handling are defined in AC1–AC9.
- Expense records must be user-scoped and safe against cross-user access.

## Clarification Decisions (Integrated)
- **Q-001 (Currency):** Single fixed base currency for the whole app: **INR**. No currency field, storage, or conversion logic in this story.
- **Q-002 (Unauthenticated behavior):** Unauthenticated `GET /expenses/new` and unauthenticated submit both redirect (`302`) to `/login?next=/expenses/new` with flash message **`Please log in to continue`**. Submitted unauthenticated form data is discarded and not replayed.
- **Q-003 (List route):** “Redirect to expense list” means redirect to **`/expenses`**.
- **Q-004 (Date authority):** Date validation is server-side only, using server time authority (not browser clock). Date input is date-only; future-date checks compare against the server’s current UTC date.
- **Q-005 (Description rules):** Description max length 255 chars, plain text only (no markdown/HTML rendering support), trim leading/trailing whitespace before storage, store `NULL` if empty after trimming, allow printable Unicode input; output safety comes from escaping on render.

## Functional Requirements
- **FR-001 (Add-expense form route):** The system shall expose `/expenses/new` for authenticated users and render fields: Amount, Category, Date (default today), Description (optional), and Save.
- **FR-002 (Authentication gate):** The system shall require authentication for expense creation workflow and apply the redirect behavior defined in Q-002.
- **FR-003 (Successful creation):** On valid submit, the system shall create one expense associated to the authenticated user account, redirect to `/expenses`, show `Expense added successfully`, and ensure the new item appears first in list ordering.
- **FR-004 (Required fields):** Amount, Category, and Date are required. Missing required fields shall block creation, show per-field validation messages, and retain previously entered values on the form.
- **FR-005 (Amount validity):** Amount shall be numeric and strictly greater than zero; otherwise reject with `Enter a valid amount greater than zero`.
- **FR-006 (Amount precision/storage):** Amount shall allow at most 2 decimal places and be persisted using fixed-point/decimal (never float). Over-precision shall reject with `Amount can have at most 2 decimal places`.
- **FR-007 (Date window):** Date must not be in the future and must not be older than 10 years from current server date basis. Violations return `Expense date cannot be in the future` or `Date is too far in the past`.
- **FR-008 (Category whitelist):** Category must be one of: Food, Transport, Utilities, Entertainment, Health, Other. Invalid category rejects with `Select a valid category`.
- **FR-009 (Description handling):** Description is optional and handled per Q-005 rules before persistence.
- **FR-010 (User data isolation):** Users shall only read/manage their own expenses; direct-object access to another user’s expense must be blocked.
- **FR-011 (DB failure safety):** Unexpected persistence failure shall not create partial records, shall roll back transaction, shall avoid leaking SQL/DB internals, and shall show `Could not save expense. Please try again`.
- **FR-012 (Base currency scope):** Expense amount semantics are INR-only in this story; multi-currency is out of scope.

## Non-Functional Requirements
- **NFR-001:** Runtime target: Python 3.11+.
- **NFR-002:** Monetary arithmetic/storage uses decimal/fixed-point only.
- **NFR-003:** Description rendering must be XSS-safe (escaped output).
- **NFR-004:** Add-expense page load target under 2 seconds in local environment.
- **NFR-005:** Test suite line coverage target at least 85%.
- **NFR-006:** Tests for this story must not rely on external DB or external APIs.
- **NFR-007:** User scoping must be enforced at data-access layer, not UI only.

## Refined Acceptance Criteria (Approval Baseline)
- **AC-001:** Authenticated visit to `/expenses/new` shows required form controls and default date behavior.
- **AC-002:** Valid submit creates one user-owned record, redirects to `/expenses`, shows success flash, and shows new record at top.
- **AC-003:** Missing required fields prevent save; show field-level messages; preserve entered values.
- **AC-004:** Amount <= 0 or non-numeric rejects with exact invalid-amount message.
- **AC-005:** Amount with >2 decimals rejects with exact precision message; persisted amount is decimal type.
- **AC-006:** Future date and too-old date reject with specified messages using server-side date authority.
- **AC-007:** Non-whitelisted category rejects with exact category message.
- **AC-008:** Cross-user expense access is prevented, including guessed IDs/routes.
- **AC-009:** Unexpected DB save errors rollback fully, hide internals, show exact generic failure message.
- **AC-010:** Unauthenticated GET/POST on add-expense flow redirect to `/login?next=/expenses/new` with `Please log in to continue`; unauthenticated submitted data is discarded.
- **AC-011:** Description normalization and storage behavior follows Q-005 exactly.
- **AC-012:** Currency behavior is fixed INR-only with no currency input/conversion.

## Out of Scope (This Story)
- Editing/deleting existing expense entries.
- Budgeting, spending limits, reports/charts/summaries.
- Multi-currency conversion and per-expense currency selection.
- Receipt/attachment upload.
- Shared/family accounts.
- Export features (CSV/PDF).
- Recurring expense entry.

## Open Questions
No material open questions remain for this story scope.

## Approval
Requirements approval has been explicitly granted by the human gate.

### Approval Evidence
- Approval Timestamp: `2026-12-01T12:50:57.812+05:30`
- Approval Event: `I approve requirements for CODEMIECAP-9`
- Decision: Requirements for `CODEMIECAP-9` are **APPROVED** for downstream Architecture.

