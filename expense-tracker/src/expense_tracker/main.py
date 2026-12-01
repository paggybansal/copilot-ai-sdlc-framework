from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Mapping, Sequence
from urllib.parse import parse_qs, urlparse

from expense_tracker.persistence.expenses import create_connection, create_schema
from expense_tracker.web.expenses import (
    RouteResponse,
    handle_expenses_list_get,
    handle_new_expense_get,
    handle_new_expense_post,
)


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
HOST_ENV_VAR = "EXPENSE_TRACKER_HOST"
PORT_ENV_VAR = "EXPENSE_TRACKER_PORT"


class StartupConfigurationError(ValueError):
    """Raised when startup configuration is invalid."""


@dataclass(frozen=True)
class StartupConfig:
    host: str
    port: int


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    content_type: str
    body: bytes
    location: str | None = None


LOCAL_DEV_SESSION: Mapping[str, object] = {"user_id": "local-dev-user"}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the Expense Tracker app locally.")
    parser.add_argument("--host", help=f"Host interface to bind (default: {DEFAULT_HOST})")
    parser.add_argument("--port", help=f"TCP port to bind (default: {DEFAULT_PORT})")
    return parser


def parse_startup_config(
    argv: Sequence[str] | None = None,
    environ: Mapping[str, str] | None = None,
) -> StartupConfig:
    args = _build_parser().parse_args(argv)
    env = environ if environ is not None else os.environ

    raw_host = args.host if args.host is not None else env.get(HOST_ENV_VAR, DEFAULT_HOST)
    host = raw_host.strip()
    if not host:
        raise StartupConfigurationError(
            f"Invalid startup configuration: host cannot be empty. "
            f"Set --host or {HOST_ENV_VAR}."
        )

    raw_port = args.port if args.port is not None else env.get(PORT_ENV_VAR, str(DEFAULT_PORT))
    try:
        port = int(raw_port)
    except (TypeError, ValueError) as exc:
        raise StartupConfigurationError(
            "Invalid startup configuration: port must be an integer between 1 and 65535. "
            f"Set --port or {PORT_ENV_VAR}."
        ) from exc

    if port < 1 or port > 65535:
        raise StartupConfigurationError(
            "Invalid startup configuration: port must be an integer between 1 and 65535. "
            f"Set --port or {PORT_ENV_VAR}."
        )

    return StartupConfig(host=host, port=port)


def _route_response_to_http_response(route_response: RouteResponse) -> HttpResponse:
    body = route_response.body.encode("utf-8")
    return HttpResponse(
        status_code=route_response.status_code,
        content_type="text/html; charset=utf-8",
        body=body,
        location=route_response.redirect_to,
    )


def _dispatch_request(
    *,
    connection,
    method: str,
    path: str,
    body: bytes = b"",
) -> HttpResponse:
    parsed = urlparse(path)
    route_path = parsed.path

    if method == "GET" and route_path == "/health":
        return HttpResponse(
            status_code=200,
            content_type="text/plain; charset=utf-8",
            body=b"ok",
        )

    if method == "GET" and route_path == "/expenses/new":
        return _route_response_to_http_response(
            handle_new_expense_get(session=LOCAL_DEV_SESSION)
        )

    if method == "POST" and route_path == "/expenses/new":
        parsed_form = parse_qs(body.decode("utf-8"), keep_blank_values=True)
        form_data = {key: values[0] if values else "" for key, values in parsed_form.items()}
        return _route_response_to_http_response(
            handle_new_expense_post(
                connection,
                session=LOCAL_DEV_SESSION,
                form_data=form_data,
            )
        )

    if method == "GET" and route_path == "/expenses":
        return _route_response_to_http_response(
            handle_expenses_list_get(
                connection,
                session=LOCAL_DEV_SESSION,
            )
        )

    return HttpResponse(
        status_code=404,
        content_type="text/plain; charset=utf-8",
        body=b"Not Found",
    )


def _request_handler(connection) -> type[BaseHTTPRequestHandler]:
    class LocalAppHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            response = _dispatch_request(connection=connection, method="GET", path=self.path)
            self.send_response(response.status_code)
            self.send_header("Content-Type", response.content_type)
            self.send_header("Content-Length", str(len(response.body)))
            if response.location is not None:
                self.send_header("Location", response.location)
            self.end_headers()
            self.wfile.write(response.body)

        def do_POST(self) -> None:  # noqa: N802
            content_length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(content_length)
            response = _dispatch_request(
                connection=connection,
                method="POST",
                path=self.path,
                body=body,
            )
            self.send_response(response.status_code)
            self.send_header("Content-Type", response.content_type)
            self.send_header("Content-Length", str(len(response.body)))
            if response.location is not None:
                self.send_header("Location", response.location)
            self.end_headers()
            self.wfile.write(response.body)

        def log_message(self, format: str, *args: object) -> None:  # noqa: A003
            return

    return LocalAppHandler


def run_local_server(config: StartupConfig) -> int:
    server_address = (config.host, config.port)
    connection = create_connection()
    create_schema(connection)
    try:
        httpd = HTTPServer(server_address, _request_handler(connection))
    except OSError as exc:
        connection.close()
        print(
            "Failed to start Expense Tracker local app: "
            f"could not bind to {config.host}:{config.port} ({exc}).",
            file=sys.stderr,
        )
        return 1

    print(
        f"Expense Tracker local app listening on http://{config.host}:{config.port}",
        flush=True,
    )
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        httpd.server_close()
        connection.close()

    return 0


def main(argv: Sequence[str] | None = None, environ: Mapping[str, str] | None = None) -> int:
    try:
        config = parse_startup_config(argv=argv, environ=environ)
    except StartupConfigurationError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return run_local_server(config)


if __name__ == "__main__":
    raise SystemExit(main())
