from __future__ import annotations

import logging
import threading
from urllib.parse import quote

from zappy.common.client import ServiceClient, require_success
from zappy.common.errors import AppError


LOG = logging.getLogger("zappy.checkout")


class CheckoutService:
    def __init__(self):
        self.cart = ServiceClient("cart")
        self.orders = ServiceClient("orders")

    def checkout(self, user_id: str, address: str, idempotency_key: str) -> dict:
        address = address.strip()
        if not address or len(address) > 240:
            raise AppError(400, "Please enter a delivery address (up to 240 characters).")
        existing = self._find_existing_order(user_id, idempotency_key)
        if existing:
            return existing
        cart = require_success(
            self.cart.call(
                "GET",
                f"/internal/v1/users/{quote(user_id, safe='')}/cart",
            )
        )
        items = cart.get("items", [])
        if not items:
            existing = self._find_existing_order(user_id, idempotency_key)
            if existing:
                return existing
            raise AppError(400, "Your cart is empty. Add a few fresh picks first.")
        order_request = {
            "user_id": user_id,
            "address": address,
            "idempotency_key": idempotency_key,
            "items": [
                {
                    "product_id": item["id"],
                    "name": item["name"],
                    "emoji": item["emoji"],
                    "price": item["price"],
                    "quantity": item["quantity"],
                }
                for item in items
            ],
        }
        result = require_success(
            self.orders.call("POST", "/internal/v1/orders", body=order_request)
        )
        return result["order"]

    def _find_existing_order(self, user_id: str, idempotency_key: str) -> dict | None:
        status, response = self.orders.call(
            "GET",
            f"/internal/v1/orders/idempotency/{quote(idempotency_key, safe='')}",
            headers={"X-Zappy-User": user_id},
        )
        if status == 404:
            return None
        if status >= 400:
            raise AppError(status, response.get("error", "Could not verify the order retry."))
        return response["order"]


class OutboxConsumer:
    def __init__(self, poll_interval: float = 1.0):
        self.orders = ServiceClient("orders")
        self.cart = ServiceClient("cart")
        self.poll_interval = poll_interval
        self.stopping = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True, name="zappy-outbox-consumer")

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.stopping.set()
        self.thread.join(timeout=3)

    def _run(self) -> None:
        while not self.stopping.is_set():
            try:
                response = require_success(
                    self.orders.call("GET", "/internal/v1/outbox?limit=50")
                )
                for event in response["events"]:
                    self._deliver(event)
            except Exception:
                LOG.exception("Outbox polling failed; events remain queued for retry.")
            self.stopping.wait(self.poll_interval)

    def _deliver(self, event: dict) -> None:
        try:
            if event["type"] == "checkout.completed":
                user_id = event["payload"]["user_id"]
                require_success(
                    self.cart.call(
                        "DELETE",
                        f"/internal/v1/users/{quote(user_id, safe='')}/cart",
                    )
                )
            require_success(
                self.orders.call(
                    "POST",
                    f"/internal/v1/outbox/{quote(event['id'], safe='')}/ack",
                )
            )
        except Exception:
            LOG.exception("Could not deliver outbox event %s; it will be retried.", event.get("id"))
