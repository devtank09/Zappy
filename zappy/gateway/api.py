from __future__ import annotations

import logging
from urllib.parse import quote

from zappy.common.client import ServiceClient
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
            raise AppError(404, "We couldn't find that page.")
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

class GatewayHandler(JsonHandler):
    service_name = "gateway"
    gateway: Gateway

    def route(self, method: str, path: str, query: dict, body: dict):
        return self.gateway.route(method, path, query, body, self.headers)
