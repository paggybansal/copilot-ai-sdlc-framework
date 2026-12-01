import unittest
from urllib.parse import urlencode
from unittest.mock import patch

from expense_tracker.persistence.expenses import create_connection, create_schema
from expense_tracker.main import (
    DEFAULT_HOST,
    DEFAULT_PORT,
    StartupConfigurationError,
    _dispatch_request,
    parse_startup_config,
    run_local_server,
)


class LocalEntrypointTests(unittest.TestCase):
    def test_parse_startup_config_uses_deterministic_defaults(self) -> None:
        config = parse_startup_config(argv=[], environ={})
        self.assertEqual(DEFAULT_HOST, config.host)
        self.assertEqual(DEFAULT_PORT, config.port)

    def test_parse_startup_config_allows_env_overrides(self) -> None:
        config = parse_startup_config(
            argv=[],
            environ={
                "EXPENSE_TRACKER_HOST": "0.0.0.0",
                "EXPENSE_TRACKER_PORT": "9001",
            },
        )
        self.assertEqual("0.0.0.0", config.host)
        self.assertEqual(9001, config.port)

    def test_parse_startup_config_cli_overrides_env(self) -> None:
        config = parse_startup_config(
            argv=["--host", "localhost", "--port", "9100"],
            environ={
                "EXPENSE_TRACKER_HOST": "0.0.0.0",
                "EXPENSE_TRACKER_PORT": "9001",
            },
        )
        self.assertEqual("localhost", config.host)
        self.assertEqual(9100, config.port)

    def test_parse_startup_config_rejects_invalid_port(self) -> None:
        with self.assertRaises(StartupConfigurationError):
            parse_startup_config(argv=["--port", "invalid"], environ={})

    def test_run_local_server_returns_non_zero_on_bind_error(self) -> None:
        config = parse_startup_config(argv=[], environ={})
        with patch("expense_tracker.main.HTTPServer", side_effect=OSError("in use")):
            exit_code = run_local_server(config)

        self.assertEqual(1, exit_code)

    def test_run_local_server_uses_non_threaded_http_server(self) -> None:
        config = parse_startup_config(argv=["--host", "127.0.0.1", "--port", "8021"], environ={})
        observed_server_type: str | None = None

        class FakeHttpServer:
            def __init__(self, server_address, handler_class) -> None:
                nonlocal observed_server_type
                observed_server_type = type(self).__name__

            def serve_forever(self) -> None:
                raise KeyboardInterrupt

            def server_close(self) -> None:
                return

        with patch("expense_tracker.main.HTTPServer", FakeHttpServer):
            exit_code = run_local_server(config)

        self.assertEqual(0, exit_code)
        self.assertEqual("FakeHttpServer", observed_server_type)

    def test_expense_route_is_reachable_via_local_dispatch(self) -> None:
        connection = create_connection()
        create_schema(connection)
        try:
            response = _dispatch_request(
                connection=connection,
                method="GET",
                path="/expenses/new",
            )
        finally:
            connection.close()

        self.assertEqual(200, response.status_code)
        self.assertIn(b"Add Expense", response.body)

    def test_post_expense_route_uses_existing_flow(self) -> None:
        connection = create_connection()
        create_schema(connection)
        payload = urlencode(
            {
                "amount": "125.50",
                "category": "Food",
                "date": "2026-01-15",
                "description": "Lunch",
            }
        ).encode("utf-8")
        try:
            post_response = _dispatch_request(
                connection=connection,
                method="POST",
                path="/expenses/new",
                body=payload,
            )
            list_response = _dispatch_request(
                connection=connection,
                method="GET",
                path="/expenses",
            )
        finally:
            connection.close()

        self.assertEqual(302, post_response.status_code)
        self.assertEqual("/expenses", post_response.location)
        self.assertIn(b"125.5 | Food | 2026-01-15 | Lunch", list_response.body)


if __name__ == "__main__":
    unittest.main()
