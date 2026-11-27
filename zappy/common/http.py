from __future__ import annotations

import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from zappy.common.errors import AppError


LOG = logging.getLogger("zappy.http")


class JsonHandler(BaseHTTPRequestHandler):
    service_name = "service"
    server_version = "ZappyService/1.0"

    def log_message(self, fmt: str, *args) -> None:
        LOG.info("%s %s", self.service_name, fmt % args)

    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def do_PATCH(self) -> None:
        self._handle()

    def do_DELETE(self) -> None:
        self._handle()

    def _handle(self) -> None:
        try:
            parsed = urlparse(self.path)
            if parsed.path == "/health":
                self.send_json(200, {"status": "ok", "service": self.service_name})
                return
            body = self.read_json() if self.command in ("POST", "PATCH") else {}
            status, result = self.route(
                self.command, parsed.path, parse_qs(parsed.query), body
            )
            self.send_json(status, result)
        except AppError as exc:
            self.send_json(exc.status, {"error": exc.message})
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            LOG.exception("Unhandled %s service error for %s %s", self.service_name, self.command, self.path)
            self.send_json(500, {"error": "Something went wrong. Please try again."})

    def route(self, method: str, path: str, query: dict, body: dict):
        raise NotImplementedError

    def read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise AppError(400, "Invalid request body.") from exc
        if length > 16_384:
            raise AppError(413, "Request body is too large.")
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise AppError(400, "Request body must be valid JSON.") from exc
        if not isinstance(payload, dict):
            raise AppError(400, "Request body must be a JSON object.")
        return payload

    def send_json(self, status: int, data: dict | list) -> None:
        encoded = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(encoded)


def serve(handler: type[JsonHandler], host: str, port: int) -> None:
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    LOG.info("%s listening on http://%s:%s", handler.service_name, host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        LOG.info("%s shutting down", handler.service_name)
    finally:
        server.server_close()
