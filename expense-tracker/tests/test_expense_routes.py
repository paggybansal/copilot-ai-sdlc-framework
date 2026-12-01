import unittest
from datetime import date
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import patch

from expense_tracker.persistence.expenses import (
    NewExpense,
    create_connection,
    create_schema,
    insert_expense,
)
from expense_tracker.validation.expenses import VALIDATION_MESSAGES
from expense_tracker.services.expenses import EXPENSE_SAVE_FAILURE_MESSAGE, ExpenseCreateResult
from expense_tracker.web.expenses import (
    EXPENSE_NOT_FOUND_MESSAGE,
    LOGIN_REQUIRED_FLASH_MESSAGE,
    NEW_EXPENSE_SUCCESS_FLASH_MESSAGE,
    handle_expense_detail_get,
    handle_expenses_list_get,
    handle_new_expense_get,
    handle_new_expense_post,
)


class ExpenseRouteFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = create_connection()
        create_schema(self.connection)

    def tearDown(self) -> None:
        self.connection.close()

    def test_authenticated_get_renders_required_controls_with_default_date(self) -> None:
        response = handle_new_expense_get(session={"user_id": "user-1"})

        self.assertEqual(200, response.status_code)
        self.assertEqual("expenses/new.html", response.template_name)
        self.assertIn('name="amount"', response.body)
        self.assertIn('name="category"', response.body)
        self.assertIn('name="date"', response.body)
        self.assertIn('name="description"', response.body)
        self.assertIn(">Save<", response.body)
        self.assertIn(
            f'value="{datetime.now(timezone.utc).date().isoformat()}"',
            response.body,
        )
        self.assertNotIn('name="currency"', response.body)

    def test_unauthenticated_get_and_post_redirect_to_login_with_flash(self) -> None:
        get_response = handle_new_expense_get(session={})
        post_response = handle_new_expense_post(
            self.connection,
            session={},
            form_data={
                "amount": "5.00",
                "category": "Food",
                "date": datetime.now(timezone.utc).date().isoformat(),
            },
        )

        self.assertEqual(302, get_response.status_code)
        self.assertEqual("/login?next=/expenses/new", get_response.redirect_to)
        self.assertEqual([LOGIN_REQUIRED_FLASH_MESSAGE], get_response.flashes)

        self.assertEqual(302, post_response.status_code)
        self.assertEqual("/login?next=/expenses/new", post_response.redirect_to)
        self.assertEqual([LOGIN_REQUIRED_FLASH_MESSAGE], post_response.flashes)

    def test_invalid_post_rerenders_with_errors_and_retains_entered_values(self) -> None:
        response = handle_new_expense_post(
            self.connection,
            session={"user_id": "user-1"},
            form_data={
                "amount": "12.55",
                "category": "",
                "date": "",
                "description": " taxi ride ",
            },
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual("expenses/new.html", response.template_name)
        self.assertIn(VALIDATION_MESSAGES["category_required"], response.body)
        self.assertIn(VALIDATION_MESSAGES["date_required"], response.body)
        self.assertIn('value="12.55"', response.body)
        self.assertIn("> taxi ride </textarea>", response.body)

    def test_valid_post_redirects_to_expenses_with_success_flash(self) -> None:
        response = handle_new_expense_post(
            self.connection,
            session={"user_id": "user-1"},
            form_data={
                "amount": "15.00",
                "category": "Food",
                "date": datetime.now(timezone.utc).date().isoformat(),
                "description": "Lunch",
            },
        )

        self.assertEqual(302, response.status_code)
        self.assertEqual("/expenses", response.redirect_to)
        self.assertEqual([NEW_EXPENSE_SUCCESS_FLASH_MESSAGE], response.flashes)

    def test_persistence_failure_rerenders_with_generic_flash_without_leaking_details(self) -> None:
        with patch(
            "expense_tracker.web.expenses.create_expense_transactional",
            return_value=ExpenseCreateResult(
                is_success=False,
                expense_id=None,
                user_message=EXPENSE_SAVE_FAILURE_MESSAGE,
            ),
        ):
            response = handle_new_expense_post(
                self.connection,
                session={"user_id": "user-1"},
                form_data={
                    "amount": "15.00",
                    "category": "Food",
                    "date": datetime.now(timezone.utc).date().isoformat(),
                    "description": "Lunch",
                },
            )

        self.assertEqual(200, response.status_code)
        self.assertEqual("expenses/new.html", response.template_name)
        self.assertEqual([EXPENSE_SAVE_FAILURE_MESSAGE], response.flashes)
        self.assertNotIn("sqlite", response.flashes[0].lower())

    def test_expenses_list_shows_only_authenticated_user_data_newest_first(self) -> None:
        insert_expense(
            self.connection,
            NewExpense(
                user_id="user-1",
                amount=Decimal("10.00"),
                category="Food",
                expense_date=date(2026, 12, 1),
                description="older",
                created_at="2026-12-01T10:00:00.000Z",
            ),
        )
        insert_expense(
            self.connection,
            NewExpense(
                user_id="user-1",
                amount=Decimal("15.00"),
                category="Transport",
                expense_date=date(2026, 12, 1),
                description="newer",
                created_at="2026-12-01T11:00:00.000Z",
            ),
        )
        insert_expense(
            self.connection,
            NewExpense(
                user_id="user-2",
                amount=Decimal("99.00"),
                category="Other",
                expense_date=date(2026, 12, 1),
                description="other-user",
                created_at="2026-12-01T12:00:00.000Z",
            ),
        )

        response = handle_expenses_list_get(self.connection, session={"user_id": "user-1"})

        self.assertEqual(200, response.status_code)
        self.assertEqual("expenses/list.html", response.template_name)
        self.assertIn("newer", response.body)
        self.assertIn("older", response.body)
        self.assertNotIn("other-user", response.body)
        self.assertLess(response.body.index("newer"), response.body.index("older"))

    def test_cross_user_guessed_expense_id_access_is_blocked(self) -> None:
        expense_id = insert_expense(
            self.connection,
            NewExpense(
                user_id="user-2",
                amount=Decimal("22.00"),
                category="Utilities",
                expense_date=date(2026, 12, 1),
                description="private",
            ),
        )

        blocked_response = handle_expense_detail_get(
            self.connection,
            session={"user_id": "user-1"},
            expense_id=expense_id,
        )

        self.assertEqual(404, blocked_response.status_code)
        self.assertEqual([EXPENSE_NOT_FOUND_MESSAGE], blocked_response.flashes)
        self.assertEqual("", blocked_response.body)

    def test_unauthenticated_list_and_detail_redirect_to_login(self) -> None:
        list_response = handle_expenses_list_get(self.connection, session={})
        detail_response = handle_expense_detail_get(self.connection, session={}, expense_id=123)

        self.assertEqual(302, list_response.status_code)
        self.assertEqual("/login?next=/expenses/new", list_response.redirect_to)
        self.assertEqual([LOGIN_REQUIRED_FLASH_MESSAGE], list_response.flashes)

        self.assertEqual(302, detail_response.status_code)
        self.assertEqual("/login?next=/expenses/new", detail_response.redirect_to)
        self.assertEqual([LOGIN_REQUIRED_FLASH_MESSAGE], detail_response.flashes)

    def test_owner_can_view_expense_detail(self) -> None:
        expense_id = insert_expense(
            self.connection,
            NewExpense(
                user_id="user-1",
                amount=Decimal("40.00"),
                category="Entertainment",
                expense_date=date(2026, 12, 1),
                description="movie",
            ),
        )

        response = handle_expense_detail_get(
            self.connection,
            session={"user_id": "user-1"},
            expense_id=expense_id,
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual("expenses/detail.html", response.template_name)
        self.assertIn('data-expense-id="', response.body)
        self.assertIn(">40<", response.body)


if __name__ == "__main__":
    unittest.main()

