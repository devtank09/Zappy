import re

from zappy.common.errors import AppError
from zappy.common.http import JsonHandler
from zappy.common.security import require_internal
from zappy.services.orders.repository import OrderRepository
from zappy.services.orders.service import OrderService


class OrdersHandler(JsonHandler):
    service_name = "orders"
    service = OrderService(OrderRepository())

    def route(self, method: str, path: str, query: dict, body: dict):
        require_internal(self.headers)
        user_id = self.headers.get("X-Zappy-User", "")
        if path == "/api/v1/orders" and method == "GET":
            self._require_user_id(user_id)
            return 200, {"orders": self.service.list_orders(user_id)}
        match = re.fullmatch(r"/api/v1/orders/([a-f0-9-]+)", path)
        if match and method == "GET":
            self._require_user_id(user_id)
            return 200, {"order": self.service.get_order(match.group(1), user_id)}
        if path == "/internal/v1/orders" and method == "POST":
            return 201, {"order": self.service.create_order(body)}
        match = re.fullmatch(r"/internal/v1/orders/idempotency/([a-zA-Z0-9-]+)", path)
        if match and method == "GET":
            user_id = self.headers.get("X-Zappy-User", "")
            if not user_id:
                raise AppError(400, "A user is required for an idempotency lookup.")
            order = self.service.find_order_by_idempotency_key(user_id, match.group(1))
            if order is None:
                raise AppError(404, "No order exists for that idempotency key.")
            return 200, {"order": order}
        if path == "/internal/v1/outbox" and method == "GET":
            return 200, {"events": self.service.pending_events()}
        match = re.fullmatch(r"/internal/v1/outbox/([^/]+)/ack", path)
        if match and method == "POST":
            self.service.mark_event_delivered(match.group(1))
            return 200, {"ok": True}
        raise AppError(404, "We couldn't find that page.")

    @staticmethod
    def _require_user_id(user_id: str) -> None:
        if not user_id:
            raise AppError(401, "Please sign in to continue.")
