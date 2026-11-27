from zappy.common.errors import AppError
from zappy.common.http import JsonHandler
from zappy.common.security import require_internal
from zappy.services.catalog.repository import CatalogRepository
from zappy.services.catalog.service import CatalogService


class CatalogHandler(JsonHandler):
    service_name = "catalog"
    service = CatalogService(CatalogRepository())

    def route(self, method: str, path: str, query: dict, body: dict):
        require_internal(self.headers)
        if path == "/api/v1/catalog/products" and method == "GET":
            products = self.service.list_products(
                query.get("category", [""])[0], query.get("q", [""])[0]
            )
            return 200, {"products": products}
        if path == "/api/v1/catalog/categories" and method == "GET":
            return 200, {"categories": self.service.categories()}
        if path.startswith("/internal/v1/products/") and method == "GET":
            product_id = path.rsplit("/", 1)[-1]
            return 200, {"product": self.service.get_product(product_id)}
        raise AppError(404, "We couldn't find that page.")
