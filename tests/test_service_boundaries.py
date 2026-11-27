import os
import tempfile
import unittest
import uuid
from pathlib import Path

from zappy.common.client import CircuitBreaker
from zappy.common.config import database_path
from zappy.common.errors import AppError
from zappy.common.security import verify_token
from zappy.gateway.api import Gateway
from zappy.services.cart.repository import CartRepository
from zappy.services.catalog.repository import CatalogRepository
from zappy.services.identity.repository import IdentityRepository
from zappy.services.identity.service import IdentityService
from zappy.services.orders.repository import OrderRepository
from zappy.services.orders.service import OrderService


class ServiceBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.data_dir = tempfile.TemporaryDirectory()
        self.previous_data_dir = os.environ.get("ZAPPY_DATA_DIR")
        os.environ["ZAPPY_DATA_DIR"] = self.data_dir.name

    def tearDown(self):
        if self.previous_data_dir is None:
            os.environ.pop("ZAPPY_DATA_DIR", None)
        else:
            os.environ["ZAPPY_DATA_DIR"] = self.previous_data_dir
        self.data_dir.cleanup()

    def test_services_initialize_separate_persistent_databases(self):
        catalog = CatalogRepository()
        cart = CartRepository()
        identity = IdentityRepository()
        orders = OrderRepository()
        catalog.initialize()
        cart.initialize()
        identity.initialize()
        orders.initialize()

        paths = {
            database_path(service).resolve()
            for service in ("catalog", "identity", "cart", "orders")
        }
        self.assertEqual(len(paths), 4)
        self.assertTrue(all(path.is_file() for path in paths))
        self.assertGreaterEqual(len(catalog.list_products()), 12)

    def test_identity_registration_and_login_use_identity_store(self):
        repository = IdentityRepository()
        repository.initialize()
        service = IdentityService(repository)
        email = f"{uuid.uuid4().hex}@example.test"

        registration = service.register("Test Shopper", email, "BasketPassword123")
        login = service.login(email, "BasketPassword123")

        self.assertEqual(registration["user"]["id"], login["user"]["id"])
        self.assertNotIn("password_hash", registration["user"])
        self.assertEqual(repository.get_by_id(registration["user"]["id"])["email"], email)

    def test_order_and_outbox_persist_together(self):
        repository = OrderRepository()
        repository.initialize()
        service = OrderService(repository)
        order = service.create_order({
            "user_id": "shopper-1",
            "idempotency_key": f"test-{uuid.uuid4()}",
            "address": "12 Green Street",
            "items": [{
                "product_id": "apple-gala",
                "name": "Gala apples",
                "emoji": "🍎",
                "price": 3.49,
                "quantity": 2,
            }],
        })

        persisted = service.get_order(order["id"], "shopper-1")
        events = service.pending_events()
        self.assertEqual(persisted["total"], 9.47)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], "checkout.completed")
        self.assertEqual(events[0]["payload"]["user_id"], "shopper-1")

    def test_malformed_bearer_tokens_fail_as_unauthorized(self):
        for token in ("", "not.a.jwt", "eyJhbGciOiJub25lIn0.e30."):
            with self.subTest(token=token), self.assertRaises(AppError) as error:
                verify_token(token)
            self.assertEqual(error.exception.status, 401)

    def test_gateway_catalog_falls_back_to_cached_products(self):
        class UnavailableCatalog:
            def call(self, method, path, **kwargs):
                raise AppError(503, "catalog unavailable")

        gateway = Gateway.__new__(Gateway)
        gateway.catalog = UnavailableCatalog()
        gateway.catalog_snapshot = [{
            "id": "apple-gala",
            "name": "Gala apples",
            "description": "Fresh & local",
            "category": "Fruits",
            "price": 3.49,
        }]

        status, response = gateway._catalog_request(
            "GET", "/api/v1/catalog/products", {"category": ["Fruits"]}
        )

        self.assertEqual(status, 200)
        self.assertTrue(response["degraded"])
        self.assertEqual(response["products"][0]["id"], "apple-gala")

    def test_service_circuit_breaker_opens_after_repeated_failures(self):
        breaker = CircuitBreaker(threshold=2, reset_seconds=60)

        def fail():
            raise AppError(503, "unavailable")

        for _ in range(2):
            with self.assertRaises(AppError):
                breaker.execute(fail)

        with self.assertRaisesRegex(AppError, "temporarily unavailable"):
            breaker.execute(lambda: "should not run")


if __name__ == "__main__":
    unittest.main()
