from __future__ import annotations

from pathlib import Path

from stt.adapters.base import Credentials, Transcript
from stt.exceptions import ProviderError
from stt.http import request_with_retry

URL = "https://routerai.ru/api/v1/audio/transcriptions"


class RouterAIAdapter:
    def __init__(self, model: str):
        self.model = model

    def transcribe(self, audio_path: str, credentials: Credentials) -> Transcript:
        path = Path(audio_path)
        headers = {"Authorization": f"Bearer {credentials.api_key}"}
        with path.open("rb") as handle:
            response = request_with_retry(
                "POST",
                URL,
                headers=headers,
                files={"file": (path.name, handle)},
                data={"model": self.model, "language": "ru"},
                timeout=180,
            )
        if response.status_code >= 400:
            raise ProviderError(response.text[:500], status_code=response.status_code)
        data = response.json()
        text = data.get("text") or ""
        if not text and isinstance(data.get("error"), dict):
            raise ProviderError(str(data["error"]))
        return Transcript(text=text, raw=data)
