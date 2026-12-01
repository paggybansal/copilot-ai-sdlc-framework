import sqlite3
import unittest
from datetime import date
from decimal import Decimal

from expense_tracker.persistence.expenses import (
    NewExpense,
    create_connection,
    create_schema,
    get_expense_for_user,
    insert_expense,
    list_expenses_for_user,
)


class ExpensePersistenceInvariantsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = create_connection()
        create_schema(self.connection)

    def tearDown(self) -> None:
        self.connection.close()

    def test_amount_column_is_decimal_and_persists_without_float(self) -> None:
        table_info = self.connection.execute("PRAGMA table_info(expenses)").fetchall()
        amount_column = next(column for column in table_info if column["name"] == "amount")

        self.assertIn("DECIMAL", str(amount_column["type"]).upper())
        self.assertNotIn("FLOAT", str(amount_column["type"]).upper())
        self.assertNotIn("REAL", str(amount_column["type"]).upper())

        expense_id = insert_expense(
            self.connection,
            NewExpense(
                user_id="user-1",
                amount=Decimal("10.55"),
                category="Food",
                expense_date=date(2026, 12, 1),
            ),
        )
        stored_amount = self.connection.execute(
            "SELECT amount FROM expenses WHERE id = ?", (expense_id,)
        ).fetchone()["amount"]
        self.assertEqual(stored_amount, Decimal("10.55"))

    def test_schema_has_no_currency_column_for_inr_only_scope(self) -> None:
        table_info = self.connection.execute("PRAGMA table_info(expenses)").fetchall()
        column_names = {str(column["name"]) for column in table_info}
        self.assertNotIn("currency", column_names)

    def test_category_whitelist_is_enforced_by_database_constraint(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            insert_expense(
                self.connection,
                NewExpense(
                    user_id="user-1",
                    amount=Decimal("5.00"),
                    category="InvalidCategory",
                    expense_date=date(2026, 12, 1),
                ),
            )

    def test_user_id_is_mandatory_and_expenses_are_user_scoped(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            insert_expense(
                self.connection,
                NewExpense(
                    user_id=None,  # type: ignore[arg-type]
                    amount=Decimal("7.50"),
                    category="Transport",
                    expense_date=date(2026, 12, 1),
                ),
            )

        insert_expense(
            self.connection,
            NewExpense(
                user_id="user-1",
                amount=Decimal("9.00"),
                category="Utilities",
                expense_date=date(2026, 12, 1),
            ),
        )
        insert_expense(
            self.connection,
            NewExpense(
                user_id="user-2",
                amount=Decimal("12.00"),
                category="Health",
                expense_date=date(2026, 12, 1),
            ),
        )

        user_1_expenses = list_expenses_for_user(self.connection, "user-1")
        self.assertEqual(1, len(user_1_expenses))
        self.assertEqual("user-1", user_1_expenses[0].user_id)

    def test_newest_first_order_has_supporting_index(self) -> None:
        insert_expense(
            self.connection,
            NewExpense(
                user_id="user-1",
                amount=Decimal("2.00"),
                category="Other",
                expense_date=date(2026, 11, 30),
                created_at="2026-11-30T10:00:00.000Z",
            ),
        )
        insert_expense(
            self.connection,
            NewExpense(
                user_id="user-1",
                amount=Decimal("3.00"),
                category="Other",
                expense_date=date(2026, 12, 1),
                created_at="2026-12-01T10:00:00.000Z",
            ),
        )

        expenses = list_expenses_for_user(self.connection, "user-1")
        self.assertEqual([Decimal("3.00"), Decimal("2.00")], [e.amount for e in expenses])

        index_sql = self.connection.execute(
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'index' AND name = 'idx_expenses_user_created_desc'
            """
        ).fetchone()["sql"]
        self.assertIn("(user_id, created_at DESC)", index_sql)

    def test_direct_object_lookup_is_user_scoped(self) -> None:
        expense_id = insert_expense(
            self.connection,
            NewExpense(
                user_id="user-2",
                amount=Decimal("8.50"),
                category="Food",
                expense_date=date(2026, 12, 1),
            ),
        )

        self.assertIsNone(
            get_expense_for_user(self.connection, user_id="user-1", expense_id=expense_id)
        )
        owned_expense = get_expense_for_user(
            self.connection, user_id="user-2", expense_id=expense_id
        )
        self.assertIsNotNone(owned_expense)
        self.assertEqual(expense_id, owned_expense.id if owned_expense else None)


if __name__ == "__main__":
    unittest.main()

