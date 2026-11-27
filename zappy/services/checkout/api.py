import re

from zappy.common.errors import AppError
from zappy.common.http import JsonHandler
from zappy.common.security import require_internal
from zappy.services.checkout.service import CheckoutService


class CheckoutHandler(JsonHandler):
    service_name = "checkout"
    service = CheckoutService()

    def route(self, method: str, path: str, query: dict, body: dict):
        require_internal(self.headers)
        if path != "/api/v1/checkout" or method != "POST":
            raise AppError(404, "We couldn't find that page.")
        user_id = self.headers.get("X-Zappy-User", "")
        if not user_id:
            raise AppError(401, "Please sign in to continue.")
        key = self.headers.get("Idempotency-Key", "")
        if not re.fullmatch(r"[a-zA-Z0-9-]{8,80}", key):
            raise AppError(400, "A valid Idempotency-Key header is required.")
        address = body.get("address")
        if not isinstance(address, str):
            raise AppError(400, "Please provide a delivery address.")
        order = self.service.checkout(user_id, address, key)
        return 201, {"order": order}
