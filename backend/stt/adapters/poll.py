from __future__ import annotations

import time

from django.conf import settings

from stt.exceptions import ProviderTimeout


def poll_until(predicate, *, interval: float | None = None, max_sec: float | None = None):
    interval = settings.STT_POLL_INTERVAL_SEC if interval is None else interval
    max_sec = settings.STT_POLL_MAX_SEC if max_sec is None else max_sec
    deadline = time.monotonic() + max_sec
    last = None
    while time.monotonic() < deadline:
        last = predicate()
        if last is not None:
            return last
        time.sleep(interval)
    raise ProviderTimeout("Превышено время ожидания ответа провайдера")
