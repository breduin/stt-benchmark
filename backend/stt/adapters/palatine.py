from __future__ import annotations

from pathlib import Path

from stt.adapters.base import Credentials, Transcript
from stt.adapters.poll import poll_until
from stt.exceptions import ProviderError
from stt.http import request_with_retry

CREATE_URL = "https://api.palatine.ru/api/v1/transcribe/do_transcribe"
STATUS_URL = "https://api.palatine.ru/api/v1/transcribe/task_status/{id}"
DONE_URL = "https://api.palatine.ru/api/v1/transcribe/task_done/{id}"


class PalatineAdapter:
    def transcribe(self, audio_path: str, credentials: Credentials) -> Transcript:
        headers = {"Authorization": f"Bearer {credentials.api_key}"}
        path = Path(audio_path)
        with path.open("rb") as handle:
            response = request_with_retry(
                "POST",
                CREATE_URL,
                headers=headers,
                params={"model": "palatine_large_highspeed", "fast_inference": "true"},
                files={"file": (path.name, handle)},
                timeout=120,
            )
        if response.status_code >= 400:
            raise ProviderError(response.text[:500], status_code=response.status_code)
        payload = response.json()
        task_id = payload.get("task_id") or payload.get("id")
        if not task_id:
            raise ProviderError("Palatine не вернул task_id")

        def _check():
            result = request_with_retry(
                "GET",
                STATUS_URL.format(id=task_id),
                headers=headers,
                params={"response_format": "json"},
                timeout=60,
            )
            if result.status_code == 409:
                return None
            if result.status_code >= 400:
                raise ProviderError(result.text[:500], status_code=result.status_code)
            data = result.json()
            status = str(data.get("status") or "")
            if status in {"pending", "scheduled", "processing"}:
                return None
            if status == "error":
                raise ProviderError(str(data.get("error") or data))
            if status != "success":
                return None
            inner = data.get("data") or {}
            text = inner.get("text") or data.get("text") or ""
            return Transcript(text=text, raw=data)

        transcript = poll_until(_check)
        request_with_retry("POST", DONE_URL.format(id=task_id), headers=headers, timeout=30)
        return transcript
