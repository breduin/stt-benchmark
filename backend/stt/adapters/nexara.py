from __future__ import annotations

from django.conf import settings

from stt.adapters.base import Credentials, Transcript
from stt.exceptions import ProviderError, ProviderTimeout


class NexaraAdapter:
    def transcribe(self, audio_path: str, credentials: Credentials) -> Transcript:
        try:
            from nexara import JobTimeoutError, Nexara
        except ImportError as exc:
            raise ProviderError("Пакет nexara не установлен") from exc

        client = Nexara(api_key=credentials.api_key)
        try:
            job = client.transcriptions.create_job(file=audio_path)
            result = job.wait(timeout=settings.STT_POLL_MAX_SEC)
        except JobTimeoutError as exc:
            raise ProviderTimeout(str(exc)) from exc
        except Exception as exc:
            name = type(exc).__name__
            if "timeout" in name.lower() or "timeout" in str(exc).lower():
                raise ProviderTimeout(str(exc)) from exc
            raise ProviderError(str(exc)) from exc

        text = getattr(result, "text", None) or ""
        if hasattr(result, "transcription") and getattr(result.transcription, "text", None):
            text = result.transcription.text
        raw = result.model_dump() if hasattr(result, "model_dump") else {"text": text}
        return Transcript(text=text, raw=raw if isinstance(raw, dict) else {"text": text})
