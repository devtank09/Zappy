from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import sqlite3
import time
import uuid

from zappy.common.errors import AppError
from zappy.common.security import issue_token, verify_token
from zappy.services.identity.repository import IdentityRepository


class IdentityService:
    def __init__(self, repository: IdentityRepository):
        self.repository = repository

    @staticmethod
    def _hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
        salt = salt or secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
        return base64.urlsafe_b64encode(digest).decode(), base64.urlsafe_b64encode(salt).decode()

    def register(self, name: str, email: str, password: str) -> dict:
        name, email = name.strip(), email.strip().lower()
        if not name or len(name) > 80:
            raise AppError(400, "Please enter your name.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise AppError(400, "Please enter a valid email address.")
        if len(password) < 8 or len(password) > 256:
            raise AppError(400, "Your password must be between 8 and 256 characters.")
        password_hash, password_salt = self._hash_password(password)
        user = {
            "id": str(uuid.uuid4()),
            "email": email,
            "name": name,
            "password_hash": password_hash,
            "password_salt": password_salt,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        try:
            self.repository.create_user(user)
        except sqlite3.IntegrityError as exc:
            raise AppError(409, "An account with that email already exists.") from exc
        public_user = {"id": user["id"], "name": name, "email": email}
        return {"user": public_user, "token": issue_token(public_user)}

    def login(self, email: str, password: str) -> dict:
        if not isinstance(email, str) or not isinstance(password, str):
            raise AppError(400, "Please provide your email and password.")
        if len(password) > 256:
            raise AppError(400, "Your password must be at most 256 characters.")
        user = self.repository.get_by_email(email.strip().lower())
        if user is None:
            raise AppError(401, "Email or password is incorrect.")
        expected, _ = self._hash_password(
            password,
            base64.urlsafe_b64decode(user["password_salt"]),
        )
        if not hmac.compare_digest(expected, user["password_hash"]):
            raise AppError(401, "Email or password is incorrect.")
        public_user = {"id": user["id"], "name": user["name"], "email": user["email"]}
        return {"user": public_user, "token": issue_token(public_user)}

    def current_user(self, authorization: str) -> dict:
        if not authorization.startswith("Bearer "):
            raise AppError(401, "Please sign in to continue.")
        claims = verify_token(authorization[7:])
        user = self.repository.get_by_id(claims["id"])
        if user is None:
            raise AppError(401, "Please sign in to continue.")
        return dict(user)
