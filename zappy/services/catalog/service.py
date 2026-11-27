from zappy.common.errors import AppError
from zappy.services.catalog.repository import CatalogRepository


class CatalogService:
    def __init__(self, repository: CatalogRepository):
        self.repository = repository

    def list_products(self, category: str = "", query: str = "") -> list[dict]:
        if len(category) > 80 or len(query) > 120:
            raise AppError(400, "Category or search query is too long.")
        return self.repository.list_products(category.strip(), query.strip())

    def get_product(self, product_id: str) -> dict:
        product = self.repository.get_product(product_id)
        if product is None:
            raise AppError(404, "That product is no longer available.")
        return product

    def categories(self) -> list[str]:
        return self.repository.categories()
