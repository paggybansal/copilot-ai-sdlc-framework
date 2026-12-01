from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional, Sequence


CATEGORY_WHITELIST: Sequence[str] = (
    "Food",
    "Transport",
    "Utilities",
    "Entertainment",
    "Health",
    "Other",
)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    amount DECIMAL NOT NULL CHECK (amount > 0 AND amount = round(amount, 2)),
    category TEXT NOT NULL CHECK (category IN ('Food', 'Transport', 'Utilities', 'Entertainment', 'Health', 'Other')),
    expense_date DATE NOT NULL CHECK (date(expense_date) IS NOT NULL),
    description TEXT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_expenses_user_created_desc
ON expenses (user_id, created_at DESC);
"""


@dataclass(frozen=True)
class NewExpense:
    user_id: str
    amount: Decimal
    category: str
    expense_date: date
    description: Optional[str] = None
    created_at: Optional[str] = None


@dataclass(frozen=True)
class ExpenseRecord:
    id: int
    user_id: str
    amount: Decimal
    category: str
    expense_date: str
    description: Optional[str]
    created_at: str


def register_decimal_support() -> None:
    sqlite3.register_adapter(Decimal, lambda value: str(value))
    sqlite3.register_converter("DECIMAL", lambda value: Decimal(value.decode("utf-8")))
    sqlite3.register_converter("DATE", lambda value: value.decode("utf-8"))


def create_connection(database: str = ":memory:") -> sqlite3.Connection:
    register_decimal_support()
    connection = sqlite3.connect(database, detect_types=sqlite3.PARSE_DECLTYPES)
    connection.row_factory = sqlite3.Row
    return connection


def create_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(SCHEMA_SQL)
    connection.commit()


def normalize_description(description: Optional[str]) -> Optional[str]:
    if description is None:
        return None

    normalized = description.strip()
    return normalized or None


def insert_expense(connection: sqlite3.Connection, payload: NewExpense, *, auto_commit: bool = True) -> int:
    normalized_description = normalize_description(payload.description)

    if payload.created_at is None:
        result = connection.execute(
            """
            INSERT INTO expenses (user_id, amount, category, expense_date, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                payload.user_id,
                payload.amount,
                payload.category,
                payload.expense_date.isoformat(),
                normalized_description,
            ),
        )
    else:
        result = connection.execute(
            """
            INSERT INTO expenses (user_id, amount, category, expense_date, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.user_id,
                payload.amount,
                payload.category,
                payload.expense_date.isoformat(),
                normalized_description,
                payload.created_at,
            ),
        )

    if auto_commit:
        connection.commit()
    return int(result.lastrowid)


def list_expenses_for_user(connection: sqlite3.Connection, user_id: str) -> list[ExpenseRecord]:
    rows = connection.execute(
        """
        SELECT id, user_id, amount, category, expense_date, description, created_at
        FROM expenses
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        """,
        (user_id,),
    ).fetchall()

    return [
        ExpenseRecord(
            id=int(row["id"]),
            user_id=str(row["user_id"]),
            amount=Decimal(str(row["amount"])),
            category=str(row["category"]),
            expense_date=str(row["expense_date"]),
            description=row["description"],
            created_at=str(row["created_at"]),
        )
        for row in rows
    ]


def get_expense_for_user(
    connection: sqlite3.Connection,
    *,
    user_id: str,
    expense_id: int,
) -> Optional[ExpenseRecord]:
    row = connection.execute(
        """
        SELECT id, user_id, amount, category, expense_date, description, created_at
        FROM expenses
        WHERE id = ? AND user_id = ?
        """,
        (expense_id, user_id),
    ).fetchone()

    if row is None:
        return None

    return ExpenseRecord(
        id=int(row["id"]),
        user_id=str(row["user_id"]),
        amount=Decimal(str(row["amount"])),
        category=str(row["category"]),
        expense_date=str(row["expense_date"]),
        description=row["description"],
        created_at=str(row["created_at"]),
    )

