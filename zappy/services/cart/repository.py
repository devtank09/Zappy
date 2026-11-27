from zappy.common.database import connect


class CartRepository:
    def initialize(self) -> None:
        with connect("cart") as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS cart_items (
                    user_id TEXT NOT NULL, product_id TEXT NOT NULL,
                    quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 99),
                    PRIMARY KEY (user_id, product_id)
                )"""
            )

    def list_items(self, user_id: str) -> list[dict]:
        with connect("cart") as db:
            rows = db.execute(
                "SELECT product_id, quantity FROM cart_items WHERE user_id = ? ORDER BY product_id",
                (user_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_item(self, user_id: str, product_id: str, quantity: int) -> None:
        with connect("cart") as db:
            db.execute(
                """INSERT INTO cart_items (user_id, product_id, quantity) VALUES (?, ?, ?)
                   ON CONFLICT(user_id, product_id) DO UPDATE SET
                   quantity = MIN(99, quantity + excluded.quantity)""",
                (user_id, product_id, quantity),
            )

    def set_quantity(self, user_id: str, product_id: str, quantity: int) -> bool:
        with connect("cart") as db:
            cursor = db.execute(
                "UPDATE cart_items SET quantity = ? WHERE user_id = ? AND product_id = ?",
                (quantity, user_id, product_id),
            )
        return cursor.rowcount > 0

    def remove_item(self, user_id: str, product_id: str) -> None:
        with connect("cart") as db:
            db.execute(
                "DELETE FROM cart_items WHERE user_id = ? AND product_id = ?",
                (user_id, product_id),
            )

    def clear(self, user_id: str) -> None:
        with connect("cart") as db:
            db.execute("DELETE FROM cart_items WHERE user_id = ?", (user_id,))
