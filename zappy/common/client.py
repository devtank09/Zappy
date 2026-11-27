from __future__ import annotations

import json
import logging
import threading
import time
import urllib.error
import urllib.request
from typing import Any

from zappy.common.config import INTERNAL_SECRET, REQUEST_TIMEOUT_SECONDS, SERVICE_URLS
from zappy.common.errors import AppError


LOG = logging.getLogger("zappy.clients")


class CircuitBreaker:
    def __init__(self, threshold: int = 3, reset_seconds: int = 15):
        self.threshold = threshold
        self.reset_seconds = reset_seconds
        self.failures = 0
        self.opened_at = 0.0
        self.lock = threading.Lock()

    def execute(self, operation):
        with self.lock:
            if self.failures >= self.threshold:
                if time.monotonic() - self.opened_at < self.reset_seconds:
                    raise AppError(503, "This service is temporarily unavailable. Please try again.")
                self.failures = 0
        try:
            result = operation()
        except AppError as exc:
            if exc.status >= 500:
                self._record_failure()
            raise
        except Exception as exc:
            self._record_failure()
            LOG.warning("Downstream service request failed: %s", exc)
            raise AppError(503, "This service is temporarily unavailable. Please try again.") from exc
        with self.lock:
            self.failures = 0
        return result

    def _record_failure(self) -> None:
        with self.lock:
            self.failures += 1
            if self.failures >= self.threshold:
                self.opened_at = time.monotonic()


class ServiceClient:
    def __init__(self, service: str):
        self.service = service
        self.base_url = SERVICE_URLS[service].rstrip("/")
        self.breaker = CircuitBreaker()

    def request(
        self,
        method: str,
        path: str,
        *,
        body: dict | None = None,
        headers: dict[str, str] | None = None,
        timeout: float = REQUEST_TIMEOUT_SECONDS,
    ) -> tuple[int, Any]:
        request_headers = {"Accept": "application/json"}
        if body is not None:
            request_headers["Content-Type"] = "application/json"
        if headers:
            request_headers.update(headers)
        request_headers["X-Zappy-Internal"] = INTERNAL_SECRET
        payload = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=payload,
            headers=request_headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read()
                return response.status, json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                result = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                result = {"error": "Downstream service returned an invalid response."}
            return exc.code, result
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise AppError(503, f"The {self.service} service is unavailable.") from exc

    def call(self, method: str, path: str, **kwargs) -> tuple[int, Any]:
        def request_and_check():
            response = self.request(method, path, **kwargs)
            status, payload = response
            if status >= 500:
                raise AppError(status, payload.get("error", "The downstream service failed."))
            return response

        return self.breaker.execute(request_and_check)


def require_success(response: tuple[int, Any]) -> Any:
    status, payload = response
    if status >= 400:
        raise AppError(status, payload.get("error", "The request could not be completed."))
    return payload
