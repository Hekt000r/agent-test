from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

LOG = logging.getLogger(__name__)


@dataclass(slots=True)
class RequestEvent:
    url: str
    status_code: int | None
    attempts: int
    error: str | None = None


@dataclass(slots=True)
class WordPressClient:
    base_url: str
    username: str | None = None
    application_password: str | None = None
    request_delay: float = 0.0
    timeout: float = 30.0
    max_retries: int = 4
    events: list[RequestEvent] = field(default_factory=list)
    total_requests: int = 0

    def _auth(self) -> tuple[str, str] | None:
        if self.username and self.application_password:
            return (self.username, self.application_password)
        return None

    def get(self, path: str, params: dict[str, Any] | None = None) -> httpx.Response:
        url = f"{self.base_url}{path if path.startswith('/') else '/' + path}"
        retryable = {408, 429, 500, 502, 503, 504}
        last_exc: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            if self.request_delay and self.total_requests:
                time.sleep(self.request_delay)
            self.total_requests += 1
            try:
                with httpx.Client(timeout=self.timeout, auth=self._auth(), headers={"User-Agent": "wordpress-audit/0.1.0"}) as client:
                    response = client.get(url, params=params)
                if response.status_code not in retryable:
                    self.events.append(RequestEvent(str(response.url), response.status_code, attempt))
                    return response
                LOG.warning("Retryable status %s for %s", response.status_code, self._redact_url(str(response.url)))
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_exc = exc
                LOG.warning("Retryable request failure for %s: %s", self._redact_url(url), type(exc).__name__)
            if attempt < self.max_retries:
                delay = min(30.0, (2 ** (attempt - 1)) + random.uniform(0, 0.5))
                time.sleep(delay)
        err = type(last_exc).__name__ if last_exc else "retryable HTTP status"
        self.events.append(RequestEvent(url, None, self.max_retries, err))
        if last_exc:
            raise last_exc
        return response  # type: ignore[possibly-undefined]

    @staticmethod
    def _redact_url(url: str) -> str:
        for key in ("password", "token", "token_auth", "application_password"):
            url = url.replace(key + "=", key + "=<redacted>")
        return url


def header_int(response: httpx.Response, name: str) -> int | None:
    for key, value in response.headers.items():
        if key.lower() == name.lower():
            try:
                return int(value)
            except ValueError:
                return None
    return None
