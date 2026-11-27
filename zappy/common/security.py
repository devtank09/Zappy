from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import time

from zappy.common.config import INTERNAL_SECRET, TOKEN_SECRET
from zappy.common.errors import AppError


TOKEN_TTL_SECONDS = 60 * 60 * 24


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def issue_token(user: dict) -> str:
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = _b64(json.dumps({
        "sub": user["id"],
        "email": user["email"],
        "name": user["name"],
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }, separators=(",", ":")).encode())
    message = f"{header}.{payload}".encode()
    signature = _b64(hmac.new(TOKEN_SECRET.encode(), message, hashlib.sha256).digest())
    return f"{header}.{payload}.{signature}"


def verify_token(token: str) -> dict:
    try:
        header, payload, signature = token.split(".")
        header_data = json.loads(base64.urlsafe_b64decode(header + "=" * (-len(header) % 4)))
        if not isinstance(header_data, dict) or header_data.get("alg") != "HS256":
            raise ValueError("Unsupported algorithm")
        message = f"{header}.{payload}".encode()
        expected = _b64(hmac.new(TOKEN_SECRET.encode(), message, hashlib.sha256).digest())
        if not hmac.compare_digest(expected, signature):
            raise ValueError("Invalid signature")
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if not isinstance(claims, dict) or int(claims["exp"]) <= int(time.time()) or not claims.get("sub"):
            raise ValueError("Expired or incomplete token")
        return {
            "id": claims["sub"],
            "email": claims["email"],
            "name": claims.get("name", ""),
        }
    except (
        ValueError,
        KeyError,
        TypeError,
        json.JSONDecodeError,
        binascii.Error,
        UnicodeDecodeError,
        AttributeError,
    ) as exc:
        raise AppError(401, "Please sign in to continue.") from exc


def require_internal(headers) -> None:
    supplied = headers.get("X-Zappy-Internal", "")
    if not hmac.compare_digest(supplied, INTERNAL_SECRET):
        raise AppError(403, "Service-to-service authentication failed.")
