from zappy.common.database import connect
from zappy.services.catalog.seed import PRODUCTS


class CatalogRepository:
    def initialize(self) -> None:
        with connect("catalog") as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS products (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL,
                    category TEXT NOT NULL, price REAL NOT NULL, emoji TEXT NOT NULL,
                    color TEXT NOT NULL, unit TEXT NOT NULL, available INTEGER NOT NULL DEFAULT 1
                )"""
            )
            if db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
                db.executemany(
                    "INSERT INTO products VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)",
                    PRODUCTS,
                )

    def list_products(self, category: str = "", query: str = "") -> list[dict]:
        sql = "SELECT * FROM products WHERE available = 1"
        values: list[str] = []
        if category and category != "All":
            sql += " AND category = ?"
            values.append(category)
        if query:
            sql += " AND (name LIKE ? OR description LIKE ? OR category LIKE ?)"
            match = f"%{query}%"
            values.extend((match, match, match))
        sql += " ORDER BY category, name"
        with connect("catalog") as db:
            return [dict(row) for row in db.execute(sql, values).fetchall()]

    def get_product(self, product_id: str) -> dict | None:
        with connect("catalog") as db:
            row = db.execute(
                "SELECT * FROM products WHERE id = ? AND available = 1", (product_id,)
            ).fetchone()
        return dict(row) if row else None

    def categories(self) -> list[str]:
        with connect("catalog") as db:
            rows = db.execute(
                "SELECT DISTINCT category FROM products WHERE available = 1 ORDER BY category"
            ).fetchall()
        return ["All", *(row["category"] for row in rows)]
