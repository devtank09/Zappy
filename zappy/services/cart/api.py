import re

from zappy.common.client import ServiceClient
from zappy.common.errors import AppError
from zappy.common.http import JsonHandler
from zappy.common.security import require_internal
from zappy.services.cart.repository import CartRepository
from zappy.services.cart.service import CartService


class CartHandler(JsonHandler):
    service_name = "cart"
    service = CartService(CartRepository(), ServiceClient("catalog"))

    def route(self, method: str, path: str, query: dict, body: dict):
        require_internal(self.headers)
        user_id = self.headers.get("X-Zappy-User", "")
        if path == "/api/v1/cart" and method == "GET":
            self._require_user_id(user_id)
            return 200, {"items": self.service.list_items(user_id)}
        if path == "/api/v1/cart/items" and method == "POST":
            self._require_user_id(user_id)
            result = self.service.add_item(
                user_id, self._string(body, "product_id"), body.get("quantity", 1)
            )
            return 200, {"items": result}
        match = re.fullmatch(r"/api/v1/cart/items/([^/]+)", path)
        if match and method == "PATCH":
            self._require_user_id(user_id)
            return 200, {"items": self.service.set_quantity(user_id, match.group(1), body.get("quantity"))}
        if match and method == "DELETE":
            self._require_user_id(user_id)
            return 200, {"items": self.service.remove_item(user_id, match.group(1))}
        match = re.fullmatch(r"/internal/v1/users/([^/]+)/cart", path)
        if match and method == "GET":
            return 200, {"items": self.service.list_items(match.group(1))}
        if match and method == "DELETE":
            self.service.clear(match.group(1))
            return 200, {"ok": True}
        raise AppError(404, "We couldn't find that page.")

    @staticmethod
    def _require_user_id(user_id: str) -> None:
        if not user_id:
            raise AppError(401, "Please sign in to continue.")

    @staticmethod
    def _string(body: dict, key: str) -> str:
        value = body.get(key)
        if not isinstance(value, str) or not value.strip():
            raise AppError(400, f"Please provide {key.replace('_', ' ')}.")
        return value
