from __future__ import annotations

from urllib.parse import quote

from zappy.common.client import ServiceClient, require_success
from zappy.common.errors import AppError
from zappy.services.cart.repository import CartRepository


class CartService:
    def __init__(self, repository: CartRepository, catalog: ServiceClient):
        self.repository = repository
        self.catalog = catalog

    def _product(self, product_id: str) -> dict:
        result = require_success(
            self.catalog.call("GET", f"/internal/v1/products/{quote(product_id, safe='')}")
        )
        return result["product"]

    def list_items(self, user_id: str) -> list[dict]:
        entries = self.repository.list_items(user_id)
        products = []
        for entry in entries:
            try:
                product = self._product(entry["product_id"])
            except AppError as exc:
                if exc.status == 404:
                    continue
                raise
            products.append({**product, "quantity": entry["quantity"]})
        return products

    def add_item(self, user_id: str, product_id: str, quantity: int) -> list[dict]:
        if not isinstance(quantity, int) or isinstance(quantity, bool) or not 1 <= quantity <= 99:
            raise AppError(400, "Quantity must be between 1 and 99.")
        self._product(product_id)
        self.repository.add_item(user_id, product_id, quantity)
        return self.list_items(user_id)

    def set_quantity(self, user_id: str, product_id: str, quantity: int) -> list[dict]:
        if not isinstance(quantity, int) or isinstance(quantity, bool) or not 1 <= quantity <= 99:
            raise AppError(400, "Quantity must be between 1 and 99.")
        self._product(product_id)
        if not self.repository.set_quantity(user_id, product_id, quantity):
            raise AppError(404, "That item isn't in your basket.")
        return self.list_items(user_id)

    def remove_item(self, user_id: str, product_id: str) -> list[dict]:
        self.repository.remove_item(user_id, product_id)
        return self.list_items(user_id)

    def clear(self, user_id: str) -> None:
        self.repository.clear(user_id)
