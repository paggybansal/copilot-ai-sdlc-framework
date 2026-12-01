import sqlite3
import unittest
from datetime import datetime, timezone

from expense_tracker.persistence.expenses import create_connection, create_schema
from expense_tracker.services.expenses import (
    EXPENSE_SAVE_FAILURE_MESSAGE,
    create_expense_transactional,
)
from expense_tracker.validation.expenses import validate_and_normalize_expense_input


class ExpenseCreationServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = create_connection()
        create_schema(self.connection)

    def tearDown(self) -> None:
        self.connection.close()

    def _valid_payload(self) -> dict[str, str]:
        return {
            "amount": "125.50",
            "category": "Food",
            "date": datetime.now(timezone.utc).date().isoformat(),
            "description": " Lunch ",
        }

    def test_valid_payload_creates_one_user_scoped_record(self) -> None:
        validated = validate_and_normalize_expense_input(self._valid_payload())
        result = create_expense_transactional(
            self.connection, user_id="user-1", validation_result=validated
        )

        self.assertTrue(result.is_success)
        self.assertIsNotNone(result.expense_id)
        self.assertIsNone(result.user_message)

        rows = self.connection.execute(
            "SELECT user_id, amount, category, description FROM expenses"
        ).fetchall()
        self.assertEqual(1, len(rows))
        self.assertEqual("user-1", rows[0]["user_id"])
        self.assertEqual("125.5", str(rows[0]["amount"]))
        self.assertEqual("Food", rows[0]["category"])
        self.assertEqual("Lunch", rows[0]["description"])

    def test_database_failure_rolls_back_without_partial_row_and_returns_safe_message(self) -> None:
        validated = validate_and_normalize_expense_input(self._valid_payload())

        def failing_insert(connection, payload):
            connection.execute(
                """
                INSERT INTO expenses (user_id, amount, category, expense_date, description)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload.user_id,
                    payload.amount,
                    payload.category,
                    payload.expense_date.isoformat(),
                    payload.description,
                ),
            )
            raise sqlite3.OperationalError("database is locked: internal detail")

        result = create_expense_transactional(
            self.connection,
            user_id="user-2",
            validation_result=validated,
            inserter=failing_insert,
        )

        self.assertFalse(result.is_success)
        self.assertIsNone(result.expense_id)
        self.assertEqual(EXPENSE_SAVE_FAILURE_MESSAGE, result.user_message)
        self.assertNotIn("database is locked", result.user_message)

        remaining_count = self.connection.execute("SELECT COUNT(*) AS c FROM expenses").fetchone()["c"]
        self.assertEqual(0, remaining_count)

    def test_invalid_validation_result_raises_before_transaction(self) -> None:
        invalid = validate_and_normalize_expense_input(
            {"amount": "", "category": "", "date": ""}
        )
        with self.assertRaises(ValueError):
            create_expense_transactional(
                self.connection,
                user_id="user-1",
                validation_result=invalid,
            )

    def test_unexpected_error_rolls_back_and_returns_safe_message(self) -> None:
        validated = validate_and_normalize_expense_input(self._valid_payload())

        def unexpected_failure(connection, payload):
            connection.execute(
                """
                INSERT INTO expenses (user_id, amount, category, expense_date, description)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload.user_id,
                    payload.amount,
                    payload.category,
                    payload.expense_date.isoformat(),
                    payload.description,
                ),
            )
            raise RuntimeError("unexpected failure detail")

        result = create_expense_transactional(
            self.connection,
            user_id="user-3",
            validation_result=validated,
            inserter=unexpected_failure,
        )

        self.assertFalse(result.is_success)
        self.assertEqual(EXPENSE_SAVE_FAILURE_MESSAGE, result.user_message)
        remaining_count = self.connection.execute("SELECT COUNT(*) AS c FROM expenses").fetchone()["c"]
        self.assertEqual(0, remaining_count)


if __name__ == "__main__":
    unittest.main()
