from __future__ import annotations

import time
from typing import Any

import httpx

from .exceptions import ProviderError

RETRY_STATUSES = {429, 502, 503}
BACKOFF = (5, 15)


def request_with_retry(
    method: str,
    url: str,
    *,
    timeout: float = 60,
    max_retries: int = 2,
    **kwargs: Any,
) -> httpx.Response:
    last_error: Exception | None = None
    attempts = max_retries + 1
    for attempt in range(attempts):
        try:
            response = httpx.request(method, url, timeout=timeout, follow_redirects=True, **kwargs)
        except httpx.TransportError as exc:
            last_error = exc
            if attempt < max_retries:
                time.sleep(BACKOFF[min(attempt, len(BACKOFF) - 1)])
                continue
            raise ProviderError(f"Ошибка сети: {exc}") from exc

        if response.status_code in RETRY_STATUSES and attempt < max_retries:
            time.sleep(BACKOFF[min(attempt, len(BACKOFF) - 1)])
            continue
        return response

    raise ProviderError(f"Ошибка сети: {last_error}")
