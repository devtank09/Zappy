from __future__ import annotations

import logging
from urllib.parse import quote

from zappy.common.client import ServiceClient
from zappy.common.config import STATIC_DIR
from zappy.common.errors import AppError
from zappy.common.http import JsonHandler
from zappy.common.security import verify_token


LOG = logging.getLogger("zappy.gateway")


class Gateway:
    def __init__(self):
        self.catalog = ServiceClient("catalog")
        self.identity = ServiceClient("identity")
        self.cart = ServiceClient("cart")
        self.checkout = ServiceClient("checkout")
        self.orders = ServiceClient("orders")
        try:
            status, response = self.catalog.call("GET", "/api/v1/catalog/products")
            self.catalog_snapshot = response.get("products", []) if status == 200 else []
        except AppError:
            self.catalog_snapshot = []
            LOG.warning("Catalog cache is empty during gateway startup.")

    def route(self, method: str, path: str, query: dict, body: dict, headers):
        if not path.startswith("/api/"):
            return self.static(path)
        if not path.startswith("/api/v1/"):
            raise AppError(404, "This API version is not available.")
        if path.startswith("/api/v1/auth/"):
            return self._identity_request(method, path, body, headers)
        if path.startswith("/api/v1/catalog/"):
            return self._catalog_request(method, path, query)
        if path.startswith("/api/v1/cart"):
            user = self._authenticated_user(headers)
            return self._proxy(
                self.cart, method, path, query, body,
                {"X-Zappy-User": user["id"]},
            )
        if path == "/api/v1/checkout":
            user = self._authenticated_user(headers)
            return self._proxy(
                self.checkout, method, path, query, body,
                {
                    "X-Zappy-User": user["id"],
                    "Idempotency-Key": headers.get("Idempotency-Key", ""),
                },
            )
        if path.startswith("/api/v1/orders"):
            user = self._authenticated_user(headers)
            return self._proxy(
                self.orders, method, path, query, body,
                {"X-Zappy-User": user["id"]},
            )
        raise AppError(404, "We couldn't find that page.")

    def _identity_request(self, method: str, path: str, body: dict, headers):
        if path in ("/api/v1/auth/register", "/api/v1/auth/login"):
            status, result = self.identity.call(method, path, body=body)
            return status, result
        if path in ("/api/v1/auth/me", "/api/v1/auth/logout"):
            user = self._authenticated_user(headers)
            if path.endswith("/logout"):
                return 200, {"ok": True}
            return 200, {"user": user}
        raise AppError(404, "We couldn't find that page.")

    def _authenticated_user(self, headers) -> dict:
        authorization = headers.get("Authorization", "")
        if not authorization.startswith("Bearer "):
            raise AppError(401, "Please sign in to continue.")
        token = authorization[7:]
        # Verify locally before contacting identity, then let identity confirm the account is active.
        claims = verify_token(token)
        status, response = self.identity.call(
            "POST",
            "/internal/v1/auth/verify",
            body={"token": token},
        )
        if status >= 400:
            raise AppError(status, response.get("error", "Please sign in to continue."))
        user = response["user"]
        if user["id"] != claims["id"]:
            raise AppError(401, "Please sign in to continue.")
        return user

    def _catalog_request(self, method: str, path: str, query: dict):
        try:
            return self._proxy(self.catalog, method, path, query, {})
        except AppError as exc:
            if exc.status != 503:
                raise
            if path == "/api/v1/catalog/products" and method == "GET":
                category = query.get("category", [""])[0]
                search = query.get("q", [""])[0].casefold()
                products = [
                    item for item in self.catalog_snapshot
                    if (not category or category == "All" or item["category"] == category)
                    and (
                        not search
                        or search in item["name"].casefold()
                        or search in item["description"].casefold()
                        or search in item["category"].casefold()
                    )
                ]
                return 200, {"products": products, "degraded": True}
            if path == "/api/v1/catalog/categories" and method == "GET":
                categories = sorted({item["category"] for item in self.catalog_snapshot})
                return 200, {"categories": ["All", *categories], "degraded": True}
            raise

    @staticmethod
    def _proxy(client: ServiceClient, method: str, path: str, query: dict, body: dict, headers=None):
        query_string = ""
        if query:
            query_string = "?" + "&".join(
                f"{quote(key)}={quote(value)}"
                for key, values in query.items()
                for value in values
            )
        return client.call(method, path + query_string, body=body if method in ("POST", "PATCH") else None, headers=headers)

    @staticmethod
    def static(path: str):
        files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
        }
        entry = files.get(path)
        if entry is None:
            raise AppError(404, "We couldn't find that page.")
        file_path = STATIC_DIR / entry[0]
        if not file_path.is_file():
            raise AppError(404, "Frontend assets are missing.")
        return 200, (entry[1], file_path.read_bytes())


class GatewayHandler(JsonHandler):
    service_name = "gateway"
    gateway: Gateway

    def route(self, method: str, path: str, query: dict, body: dict):
        return self.gateway.route(method, path, query, body, self.headers)

    def _handle(self) -> None:
        try:
            from urllib.parse import parse_qs, urlparse

            parsed = urlparse(self.path)
            if parsed.path == "/health":
                self.send_json(200, {"status": "ok", "service": self.service_name})
                return
            body = self.read_json() if self.command in ("POST", "PATCH") else {}
            status, result = self.route(
                self.command, parsed.path, parse_qs(parsed.query), body
            )
            if isinstance(result, tuple):
                content_type, content = result
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(content)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
                self.send_header(
                    "Content-Security-Policy",
                    "default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                    "font-src https://fonts.gstatic.com; script-src 'self'; img-src 'self' data:; "
                    "connect-src 'self'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
                )
                self.end_headers()
                self.wfile.write(content)
                return
            self.send_json(status, result)
        except AppError as exc:
            self.send_json(exc.status, {"error": exc.message})
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            LOG.exception("Unhandled gateway error for %s %s", self.command, self.path)
            self.send_json(500, {"error": "Something went wrong. Please try again."})
