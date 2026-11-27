import json

from zappy.common.database import connect


class OrderRepository:
    def initialize(self) -> None:
        with connect("orders") as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS orders (
                    id TEXT PRIMARY KEY, user_id TEXT NOT NULL, status TEXT NOT NULL,
                    subtotal REAL NOT NULL, delivery_fee REAL NOT NULL, total REAL NOT NULL,
                    address TEXT NOT NULL, items TEXT NOT NULL, idempotency_key TEXT NOT NULL,
                    created_at TEXT NOT NULL, UNIQUE (user_id, idempotency_key)
                )"""
            )
            db.execute(
                """CREATE TABLE IF NOT EXISTS outbox (
                    id TEXT PRIMARY KEY, type TEXT NOT NULL, payload TEXT NOT NULL,
                    delivered INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
                )"""
            )

    def create_with_event(self, order: dict, event: dict) -> None:
        with connect("orders") as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                """INSERT INTO orders
                   (id, user_id, status, subtotal, delivery_fee, total, address,
                    items, idempotency_key, created_at)
                   VALUES (:id, :user_id, :status, :subtotal, :delivery_fee, :total,
                    :address, :items, :idempotency_key, :created_at)""",
                {**order, "items": json.dumps(order["items"])},
            )
            db.execute(
                "INSERT INTO outbox (id, type, payload, created_at) VALUES (?, ?, ?, ?)",
                (event["id"], event["type"], json.dumps(event["payload"]), event["created_at"]),
            )

    def get_by_idempotency_key(self, user_id: str, key: str):
        with connect("orders") as db:
            row = db.execute(
                "SELECT * FROM orders WHERE user_id = ? AND idempotency_key = ?", (user_id, key)
            ).fetchone()
        return self._serialize(row) if row else None

    def get(self, order_id: str, user_id: str):
        with connect("orders") as db:
            row = db.execute(
                "SELECT * FROM orders WHERE id = ? AND user_id = ?", (order_id, user_id)
            ).fetchone()
        return self._serialize(row) if row else None

    def list_for_user(self, user_id: str) -> list[dict]:
        with connect("orders") as db:
            rows = db.execute(
                "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT 50",
                (user_id,),
            ).fetchall()
        return [self._serialize(row) for row in rows]

    def pending_events(self, limit: int = 50) -> list[dict]:
        with connect("orders") as db:
            rows = db.execute(
                "SELECT * FROM outbox WHERE delivered = 0 ORDER BY created_at LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": row["id"],
                "type": row["type"],
                "payload": json.loads(row["payload"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def mark_event_delivered(self, event_id: str) -> None:
        with connect("orders") as db:
            db.execute("UPDATE outbox SET delivered = 1 WHERE id = ?", (event_id,))

    @staticmethod
    def _serialize(row) -> dict:
        result = dict(row)
        result["items"] = json.loads(result["items"])
        return result
