from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Optional, Sequence

from expense_tracker.persistence.expenses import CATEGORY_WHITELIST

VALIDATION_MESSAGES = {
    "amount_required": "Amount is required",
    "category_required": "Category is required",
    "date_required": "Date is required",
    "amount_invalid": "Enter a valid amount greater than zero",
    "amount_precision": "Amount can have at most 2 decimal places",
    "category_invalid": "Select a valid category",
    "date_future": "Expense date cannot be in the future",
    "date_too_old": "Date is too far in the past",
    "description_too_long": "Description must be at most 255 characters",
}


@dataclass(frozen=True)
class ExpenseInputValidationResult:
    is_valid: bool
    amount: Optional[Decimal]
    category: Optional[str]
    expense_date: Optional[date]
    description: Optional[str]
    errors: dict[str, str]


def _is_missing(value: object) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def _parse_positive_decimal(raw_amount: object) -> tuple[Optional[Decimal], Optional[str]]:
    try:
        amount = Decimal(str(raw_amount).strip())
    except (InvalidOperation, ValueError):
        return None, VALIDATION_MESSAGES["amount_invalid"]

    if amount <= 0:
        return None, VALIDATION_MESSAGES["amount_invalid"]

    if amount.as_tuple().exponent < -2:
        return None, VALIDATION_MESSAGES["amount_precision"]

    return amount, None


def _parse_expense_date(raw_date: object) -> tuple[Optional[date], Optional[str]]:
    try:
        parsed_date = date.fromisoformat(str(raw_date).strip())
    except (TypeError, ValueError):
        return None, VALIDATION_MESSAGES["date_required"]

    utc_today = datetime.now(timezone.utc).date()
    if parsed_date > utc_today:
        return None, VALIDATION_MESSAGES["date_future"]
    oldest_allowed = _oldest_allowed_expense_date(utc_today)
    if parsed_date < oldest_allowed:
        return None, VALIDATION_MESSAGES["date_too_old"]

    return parsed_date, None


def _oldest_allowed_expense_date(utc_today: date) -> date:
    try:
        return utc_today.replace(year=utc_today.year - 10)
    except ValueError:
        return utc_today.replace(year=utc_today.year - 10, day=28)


def _normalize_description(raw_description: object) -> tuple[Optional[str], Optional[str]]:
    if raw_description is None:
        return None, None

    normalized = str(raw_description).strip()
    if normalized == "":
        return None, None
    if len(normalized) > 255:
        return None, VALIDATION_MESSAGES["description_too_long"]
    return normalized, None


def validate_and_normalize_expense_input(
    payload: dict[str, object],
    *,
    category_whitelist: Sequence[str] = CATEGORY_WHITELIST,
) -> ExpenseInputValidationResult:
    errors: dict[str, str] = {}

    amount: Optional[Decimal] = None
    category: Optional[str] = None
    expense_date: Optional[date] = None
    description: Optional[str] = None

    raw_amount = payload.get("amount")
    raw_category = payload.get("category")
    raw_date = payload.get("date")
    raw_description = payload.get("description")

    if _is_missing(raw_amount):
        errors["amount"] = VALIDATION_MESSAGES["amount_required"]
    else:
        amount, amount_error = _parse_positive_decimal(raw_amount)
        if amount_error:
            errors["amount"] = amount_error

    if _is_missing(raw_category):
        errors["category"] = VALIDATION_MESSAGES["category_required"]
    else:
        parsed_category = str(raw_category).strip()
        if parsed_category not in category_whitelist:
            errors["category"] = VALIDATION_MESSAGES["category_invalid"]
        else:
            category = parsed_category

    if _is_missing(raw_date):
        errors["date"] = VALIDATION_MESSAGES["date_required"]
    else:
        expense_date, date_error = _parse_expense_date(raw_date)
        if date_error:
            errors["date"] = date_error

    description, description_error = _normalize_description(raw_description)
    if description_error:
        errors["description"] = description_error

    return ExpenseInputValidationResult(
        is_valid=not errors,
        amount=amount,
        category=category,
        expense_date=expense_date,
        description=description,
        errors=errors,
    )
