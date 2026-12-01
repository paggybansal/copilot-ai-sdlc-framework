import unittest
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from expense_tracker.validation.expenses import (
    VALIDATION_MESSAGES,
    _oldest_allowed_expense_date,
    validate_and_normalize_expense_input,
)


class ExpenseInputValidationTests(unittest.TestCase):
    @staticmethod
    def _oldest_allowed(utc_today):
        try:
            return utc_today.replace(year=utc_today.year - 10)
        except ValueError:
            return utc_today.replace(year=utc_today.year - 10, day=28)

    def test_required_field_messages_are_exact(self) -> None:
        result = validate_and_normalize_expense_input({})

        self.assertFalse(result.is_valid)
        self.assertEqual(
            {
                "amount": VALIDATION_MESSAGES["amount_required"],
                "category": VALIDATION_MESSAGES["category_required"],
                "date": VALIDATION_MESSAGES["date_required"],
            },
            result.errors,
        )

    def test_amount_must_be_numeric_positive_and_with_at_most_two_decimals(self) -> None:
        base_payload = {
            "category": "Food",
            "date": datetime.now(timezone.utc).date().isoformat(),
        }

        non_numeric = validate_and_normalize_expense_input({**base_payload, "amount": "abc"})
        self.assertEqual(VALIDATION_MESSAGES["amount_invalid"], non_numeric.errors["amount"])

        zero_value = validate_and_normalize_expense_input({**base_payload, "amount": "0"})
        self.assertEqual(VALIDATION_MESSAGES["amount_invalid"], zero_value.errors["amount"])

        three_decimals = validate_and_normalize_expense_input({**base_payload, "amount": "10.999"})
        self.assertEqual(VALIDATION_MESSAGES["amount_precision"], three_decimals.errors["amount"])

        valid = validate_and_normalize_expense_input({**base_payload, "amount": "10.50"})
        self.assertTrue(valid.is_valid)
        self.assertEqual(Decimal("10.50"), valid.amount)

    def test_category_must_be_whitelisted(self) -> None:
        result = validate_and_normalize_expense_input(
            {
                "amount": "1.00",
                "category": "Travel",
                "date": datetime.now(timezone.utc).date().isoformat(),
            }
        )

        self.assertFalse(result.is_valid)
        self.assertEqual(VALIDATION_MESSAGES["category_invalid"], result.errors["category"])

    def test_date_window_uses_server_utc_authority(self) -> None:
        utc_today = datetime.now(timezone.utc).date()
        future_date = (utc_today + timedelta(days=1)).isoformat()
        oldest_allowed = self._oldest_allowed(utc_today)
        too_old_date = (oldest_allowed - timedelta(days=1)).isoformat()

        base_payload = {"amount": "5.00", "category": "Health"}
        future = validate_and_normalize_expense_input({**base_payload, "date": future_date})
        too_old = validate_and_normalize_expense_input({**base_payload, "date": too_old_date})
        boundary_valid = validate_and_normalize_expense_input(
            {**base_payload, "date": oldest_allowed.isoformat()}
        )

        self.assertEqual(VALIDATION_MESSAGES["date_future"], future.errors["date"])
        self.assertEqual(VALIDATION_MESSAGES["date_too_old"], too_old.errors["date"])
        self.assertTrue(boundary_valid.is_valid)

    def test_invalid_date_format_returns_date_required_message(self) -> None:
        result = validate_and_normalize_expense_input(
            {"amount": "5.00", "category": "Food", "date": "not-a-date"}
        )

        self.assertFalse(result.is_valid)
        self.assertEqual(VALIDATION_MESSAGES["date_required"], result.errors["date"])

    def test_oldest_allowed_date_handles_leap_day(self) -> None:
        leap_day = datetime(2024, 2, 29, tzinfo=timezone.utc).date()
        self.assertEqual(date(2014, 2, 28), _oldest_allowed_expense_date(leap_day))

    def test_description_is_trimmed_length_limited_and_empty_normalizes_to_none(self) -> None:
        base_payload = {
            "amount": "5.00",
            "category": "Other",
            "date": datetime.now(timezone.utc).date().isoformat(),
        }

        trimmed = validate_and_normalize_expense_input({**base_payload, "description": "  cab fare  "})
        self.assertTrue(trimmed.is_valid)
        self.assertEqual("cab fare", trimmed.description)

        empty = validate_and_normalize_expense_input({**base_payload, "description": "   "})
        self.assertTrue(empty.is_valid)
        self.assertIsNone(empty.description)

        too_long_description = "x" * 256
        too_long = validate_and_normalize_expense_input(
            {**base_payload, "description": too_long_description}
        )
        self.assertFalse(too_long.is_valid)
        self.assertEqual(
            VALIDATION_MESSAGES["description_too_long"], too_long.errors["description"]
        )

    def test_currency_field_is_ignored_for_inr_only_story_scope(self) -> None:
        result = validate_and_normalize_expense_input(
            {
                "amount": "99.99",
                "category": "Other",
                "date": datetime.now(timezone.utc).date().isoformat(),
                "currency": "USD",
            }
        )

        self.assertTrue(result.is_valid)
        self.assertEqual(Decimal("99.99"), result.amount)
        self.assertNotIn("currency", result.errors)


if __name__ == "__main__":
    unittest.main()
