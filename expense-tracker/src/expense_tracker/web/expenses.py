from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from html import escape
from typing import Mapping, Sequence

import sqlite3

from expense_tracker.persistence.expenses import (
    CATEGORY_WHITELIST,
    get_expense_for_user,
    list_expenses_for_user,
)
from expense_tracker.services.expenses import create_expense_transactional
from expense_tracker.validation.expenses import validate_and_normalize_expense_input

LOGIN_REQUIRED_FLASH_MESSAGE = "Please log in to continue"
NEW_EXPENSE_SUCCESS_FLASH_MESSAGE = "Expense added successfully"
NEW_EXPENSE_ROUTE = "/expenses/new"
LOGIN_ROUTE = "/login?next=/expenses/new"
EXPENSE_LIST_ROUTE = "/expenses"
EXPENSE_NOT_FOUND_MESSAGE = "Expense not found"


@dataclass(frozen=True)
class ExpenseFormState:
    amount: str
    category: str
    date: str
    description: str
    errors: dict[str, str]


@dataclass(frozen=True)
class RouteResponse:
    status_code: int
    body: str
    flashes: list[str]
    redirect_to: str | None = None
    template_name: str | None = None


def _is_authenticated(session: Mapping[str, object]) -> bool:
    user_id = session.get("user_id")
    return bool(user_id)


def _utc_today_iso() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _login_redirect() -> RouteResponse:
    return RouteResponse(
        status_code=302,
        redirect_to=LOGIN_ROUTE,
        body="",
        flashes=[LOGIN_REQUIRED_FLASH_MESSAGE],
    )


def _build_form_state(form_data: Mapping[str, object], errors: dict[str, str]) -> ExpenseFormState:
    return ExpenseFormState(
        amount=str(form_data.get("amount", "")),
        category=str(form_data.get("category", "")),
        date=str(form_data.get("date", "")),
        description=str(form_data.get("description", "")),
        errors=errors,
    )


def _render_form(form: ExpenseFormState, *, category_whitelist: Sequence[str]) -> str:
    options: list[str] = []
    for category in category_whitelist:
        selected = ' selected="selected"' if form.category == category else ""
        options.append(
            f'<option value="{escape(category)}"{selected}>{escape(category)}</option>'
        )

    def field_error(field_name: str) -> str:
        message = form.errors.get(field_name)
        if not message:
            return ""
        return (
            f'<p class="error" data-error-for="{escape(field_name)}">'
            f"{escape(message)}</p>"
        )

    return (
        "<h1>Add Expense</h1>"
        '<form method="post" action="/expenses/new">'
        '<label for="amount">Amount</label>'
        f'<input id="amount" name="amount" value="{escape(form.amount)}"/>'
        f"{field_error('amount')}"
        '<label for="category">Category</label>'
        '<select id="category" name="category">'
        '<option value="">Select</option>'
        f"{''.join(options)}"
        "</select>"
        f"{field_error('category')}"
        '<label for="date">Date</label>'
        f'<input id="date" name="date" value="{escape(form.date)}"/>'
        f"{field_error('date')}"
        '<label for="description">Description</label>'
        f'<textarea id="description" name="description">{escape(form.description)}</textarea>'
        f"{field_error('description')}"
        '<button type="submit">Save</button>'
        "</form>"
    )


def handle_new_expense_get(
    *,
    session: Mapping[str, object],
    category_whitelist: Sequence[str] = CATEGORY_WHITELIST,
) -> RouteResponse:
    if not _is_authenticated(session):
        return _login_redirect()

    form_state = ExpenseFormState(
        amount="",
        category="",
        date=_utc_today_iso(),
        description="",
        errors={},
    )
    return RouteResponse(
        status_code=200,
        template_name="expenses/new.html",
        body=_render_form(form_state, category_whitelist=category_whitelist),
        flashes=[],
    )


def handle_new_expense_post(
    connection: sqlite3.Connection,
    *,
    session: Mapping[str, object],
    form_data: Mapping[str, object],
    category_whitelist: Sequence[str] = CATEGORY_WHITELIST,
) -> RouteResponse:
    if not _is_authenticated(session):
        return _login_redirect()

    validation_result = validate_and_normalize_expense_input(
        dict(form_data), category_whitelist=category_whitelist
    )
    if not validation_result.is_valid:
        form_state = _build_form_state(form_data, validation_result.errors)
        return RouteResponse(
            status_code=200,
            template_name="expenses/new.html",
            body=_render_form(form_state, category_whitelist=category_whitelist),
            flashes=[],
        )

    create_result = create_expense_transactional(
        connection,
        user_id=str(session["user_id"]),
        validation_result=validation_result,
    )
    if create_result.is_success:
        return RouteResponse(
            status_code=302,
            redirect_to=EXPENSE_LIST_ROUTE,
            body="",
            flashes=[NEW_EXPENSE_SUCCESS_FLASH_MESSAGE],
        )

    form_state = _build_form_state(form_data, {})
    return RouteResponse(
        status_code=200,
        template_name="expenses/new.html",
        body=_render_form(form_state, category_whitelist=category_whitelist),
        flashes=[create_result.user_message] if create_result.user_message else [],
    )


def handle_expenses_list_get(
    connection: sqlite3.Connection,
    *,
    session: Mapping[str, object],
) -> RouteResponse:
    if not _is_authenticated(session):
        return _login_redirect()

    expenses = list_expenses_for_user(connection, str(session["user_id"]))
    items = "".join(
        (
            '<li data-expense-id="'
            f'{expense.id}'
            '">'
            f"{escape(str(expense.amount))} | {escape(expense.category)} | "
            f"{escape(expense.expense_date)} | {escape(expense.description or '')}"
            "</li>"
        )
        for expense in expenses
    )
    return RouteResponse(
        status_code=200,
        template_name="expenses/list.html",
        body=f"<h1>Expenses</h1><ul>{items}</ul>",
        flashes=[],
    )


def handle_expense_detail_get(
    connection: sqlite3.Connection,
    *,
    session: Mapping[str, object],
    expense_id: int,
) -> RouteResponse:
    if not _is_authenticated(session):
        return _login_redirect()

    expense = get_expense_for_user(
        connection,
        user_id=str(session["user_id"]),
        expense_id=expense_id,
    )
    if expense is None:
        return RouteResponse(
            status_code=404,
            body="",
            flashes=[EXPENSE_NOT_FOUND_MESSAGE],
        )

    return RouteResponse(
        status_code=200,
        template_name="expenses/detail.html",
        body=(
            "<h1>Expense</h1>"
            f'<div data-expense-id="{expense.id}">{escape(str(expense.amount))}</div>'
        ),
        flashes=[],
    )

