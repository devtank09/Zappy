from zappy.common.database import connect


class IdentityRepository:
    def initialize(self) -> None:
        with connect("identity") as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL, password_hash TEXT NOT NULL,
                    password_salt TEXT NOT NULL, created_at TEXT NOT NULL
                )"""
            )

    def create_user(self, user: dict) -> None:
        with connect("identity") as db:
            db.execute(
                """INSERT INTO users
                   (id, email, name, password_hash, password_salt, created_at)
                   VALUES (:id, :email, :name, :password_hash, :password_salt, :created_at)""",
                user,
            )

    def get_by_email(self, email: str):
        with connect("identity") as db:
            return db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

    def get_by_id(self, user_id: str):
        with connect("identity") as db:
            return db.execute(
                "SELECT id, email, name FROM users WHERE id = ?", (user_id,)
            ).fetchone()
