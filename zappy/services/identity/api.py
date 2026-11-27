from zappy.common.errors import AppError
from zappy.common.http import JsonHandler
from zappy.common.security import require_internal
from zappy.services.identity.repository import IdentityRepository
from zappy.services.identity.service import IdentityService


class IdentityHandler(JsonHandler):
    service_name = "identity"
    service = IdentityService(IdentityRepository())

    def route(self, method: str, path: str, query: dict, body: dict):
        require_internal(self.headers)
        if path == "/api/v1/auth/register" and method == "POST":
            result = self.service.register(
                self._string(body, "name"),
                self._string(body, "email"),
                self._string(body, "password"),
            )
            return 201, result
        if path == "/api/v1/auth/login" and method == "POST":
            result = self.service.login(body.get("email"), body.get("password"))
            return 200, result
        if path == "/api/v1/auth/me" and method == "GET":
            return 200, {"user": self.service.current_user(self.headers.get("Authorization", ""))}
        if path == "/internal/v1/auth/verify" and method == "POST":
            user = self.service.current_user(f"Bearer {self._string(body, 'token')}")
            return 200, {"user": user}
        if path == "/api/v1/auth/logout" and method == "POST":
            self.service.current_user(self.headers.get("Authorization", ""))
            return 200, {"ok": True}
        raise AppError(404, "We couldn't find that page.")

    @staticmethod
    def _string(body: dict, key: str) -> str:
        value = body.get(key)
        if not isinstance(value, str) or not value.strip():
            raise AppError(400, f"Please provide {key.replace('_', ' ')}.")
        return value
