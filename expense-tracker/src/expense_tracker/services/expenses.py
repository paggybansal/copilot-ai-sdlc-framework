from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from typing import Callable, Optional

from expense_tracker.persistence.expenses import NewExpense, insert_expense
from expense_tracker.validation.expenses import ExpenseInputValidationResult

EXPENSE_SAVE_FAILURE_MESSAGE = "Could not save expense. Please try again"
_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class ExpenseCreateResult:
    is_success: bool
    expense_id: Optional[int]
    user_message: Optional[str] = None


def create_expense_transactional(
    connection: sqlite3.Connection,
    *,
    user_id: str,
    validation_result: ExpenseInputValidationResult,
    inserter: Callable[[sqlite3.Connection, NewExpense], int] | None = None,
) -> ExpenseCreateResult:
    if not validation_result.is_valid:
        raise ValueError("Validation result must be valid before create call.")

    insert_fn = inserter or (lambda conn, payload: insert_expense(conn, payload, auto_commit=False))
    payload = NewExpense(
        user_id=user_id,
        amount=validation_result.amount,  # type: ignore[arg-type]
        category=validation_result.category,  # type: ignore[arg-type]
        expense_date=validation_result.expense_date,  # type: ignore[arg-type]
        description=validation_result.description,
    )

    try:
        connection.execute("BEGIN")
        expense_id = insert_fn(connection, payload)
        connection.commit()
        return ExpenseCreateResult(is_success=True, expense_id=expense_id)
    except sqlite3.Error:
        connection.rollback()
        _LOGGER.exception("Expense persistence failed for user_id=%s", user_id)
    except Exception:
        connection.rollback()
        _LOGGER.exception("Unexpected expense creation failure for user_id=%s", user_id)

    return ExpenseCreateResult(
        is_success=False,
        expense_id=None,
        user_message=EXPENSE_SAVE_FAILURE_MESSAGE,
    )
