from __future__ import annotations

import re
import sqlite3
import time
import uuid

from zappy.common.errors import AppError
from zappy.services.orders.repository import OrderRepository


class OrderService:
    def __init__(self, repository: OrderRepository):
        self.repository = repository

    def create_order(self, payload: dict) -> dict:
        user_id = payload.get("user_id")
        key = payload.get("idempotency_key")
        address = payload.get("address")
        items = payload.get("items")
        if not isinstance(user_id, str) or not user_id:
            raise AppError(400, "A user is required for an order.")
        if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9-]{8,80}", key):
            raise AppError(400, "A valid Idempotency-Key header is required.")
        if not isinstance(address, str) or not address.strip() or len(address.strip()) > 240:
            raise AppError(400, "Please enter a delivery address (up to 240 characters).")
        if not isinstance(items, list) or not items:
            raise AppError(400, "An order must contain at least one item.")
        existing = self.repository.get_by_idempotency_key(user_id, key)
        if existing:
            return existing
        safe_items = []
        for item in items:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("product_id"), str)
                or not isinstance(item.get("name"), str)
                or not isinstance(item.get("price"), (int, float))
                or isinstance(item.get("price"), bool)
                or item["price"] < 0
                or not isinstance(item.get("quantity"), int)
                or isinstance(item.get("quantity"), bool)
                or not 1 <= item["quantity"] <= 99
            ):
                raise AppError(400, "An order item is invalid.")
            safe_items.append({
                "product_id": item["product_id"],
                "name": item["name"],
                "emoji": str(item.get("emoji", "")),
                "price": round(float(item["price"]), 2),
                "quantity": item["quantity"],
            })
        subtotal = round(sum(item["price"] * item["quantity"] for item in safe_items), 2)
        delivery_fee = 0 if subtotal >= 35 else 2.49
        created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        order = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "status": "confirmed",
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "total": round(subtotal + delivery_fee, 2),
            "address": address.strip(),
            "items": safe_items,
            "idempotency_key": key,
            "created_at": created_at,
        }
        event = {
            "id": str(uuid.uuid4()),
            "type": "checkout.completed",
            "payload": {"user_id": user_id},
            "created_at": created_at,
        }
        try:
            self.repository.create_with_event(order, event)
        except sqlite3.IntegrityError as exc:
            existing = self.repository.get_by_idempotency_key(user_id, key)
            if existing:
                return existing
            raise
        return self.repository.get(order["id"], user_id)

    def get_order(self, order_id: str, user_id: str) -> dict:
        order = self.repository.get(order_id, user_id)
        if order is None:
            raise AppError(404, "We couldn't find that order.")
        return order

    def find_order_by_idempotency_key(self, user_id: str, key: str) -> dict | None:
        return self.repository.get_by_idempotency_key(user_id, key)

    def list_orders(self, user_id: str) -> list[dict]:
        return self.repository.list_for_user(user_id)

    def pending_events(self) -> list[dict]:
        return self.repository.pending_events()

    def mark_event_delivered(self, event_id: str) -> None:
        self.repository.mark_event_delivered(event_id)
