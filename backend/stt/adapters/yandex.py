from __future__ import annotations

import base64
from pathlib import Path

from stt.adapters.base import Credentials, Transcript
from stt.adapters.poll import poll_until
from stt.exceptions import ProviderError
from stt.http import request_with_retry

RECOGNIZE_URL = "https://stt.api.cloud.yandex.net/stt/v3/recognizeFileAsync"
RESULT_URL = "https://stt.api.cloud.yandex.net/stt/v3/getRecognition"

CONTAINER_BY_EXT = {
    ".mp3": "MP3",
    ".wav": "WAV",
    ".ogg": "OGG_OPUS",
    ".m4a": "MP3",
    ".flac": "WAV",
    ".webm": "OGG_OPUS",
}


class YandexAdapter:
    def transcribe(self, audio_path: str, credentials: Credentials) -> Transcript:
        folder_id = (credentials.extra or {}).get("folder_id")
        if not folder_id:
            raise ProviderError("Для Yandex нужен folder_id")

        path = Path(audio_path)
        container = CONTAINER_BY_EXT.get(path.suffix.lower(), "MP3")
        content = base64.b64encode(path.read_bytes()).decode()
        headers = {
            "Authorization": f"Api-Key {credentials.api_key}",
            "x-folder-id": folder_id,
            "Content-Type": "application/json",
        }
        payload = {
            "content": content,
            "recognitionModel": {
                "model": "general",
                "audioFormat": {
                    "containerAudio": {"containerAudioType": container}
                },
                "languageRestriction": {
                    "restrictionType": "WHITELIST",
                    "languageCode": ["ru-RU"],
                },
            },
        }
        response = request_with_retry("POST", RECOGNIZE_URL, headers=headers, json=payload, timeout=120)
        if response.status_code >= 400:
            raise ProviderError(self._error_text(response), status_code=response.status_code)
        operation = response.json()
        operation_id = operation.get("id") or operation.get("operationId")
        if not operation_id:
            raise ProviderError("Yandex не вернул operation id")

        def _check():
            result = request_with_retry(
                "GET",
                RESULT_URL,
                headers=headers,
                params={"operation_id": operation_id},
                timeout=60,
            )
            if result.status_code == 404:
                return None
            if result.status_code >= 400:
                raise ProviderError(self._error_text(result), status_code=result.status_code)
            data = result.json()
            if isinstance(data, dict) and data.get("done") is False:
                return None
            text = self._extract_text(data)
            if text is None:
                return None
            return Transcript(text=text, raw=data if isinstance(data, dict) else {"chunks": data})

        return poll_until(_check)

    @staticmethod
    def _error_text(response) -> str:
        try:
            payload = response.json()
        except ValueError:
            return response.text[:500]
        if isinstance(payload, dict):
            return str(payload.get("message") or payload.get("error") or payload)
        return str(payload)

    @staticmethod
    def _extract_text(data) -> str | None:
        chunks = data
        if isinstance(data, dict):
            if data.get("error"):
                raise ProviderError(str(data["error"]))
            chunks = data.get("result") or data.get("response") or data.get("chunks") or data
        texts: list[str] = []
        if isinstance(chunks, list):
            items = chunks
        elif isinstance(chunks, dict):
            items = chunks.get("result") or chunks.get("chunks") or [chunks]
        else:
            return None

        for item in items:
            if not isinstance(item, dict):
                continue
            alt = None
            final = item.get("final") or item.get("result") or item
            if isinstance(final, dict):
                alternatives = (
                    final.get("alternatives")
                    or (final.get("finalRefinement") or {}).get("normalizedText", {}).get("alternatives")
                    or []
                )
                if alternatives:
                    alt = alternatives[0].get("text")
            if alt:
                texts.append(alt)
        if texts:
            return " ".join(texts).strip()
        return None
