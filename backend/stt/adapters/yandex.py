from __future__ import annotations

import base64
import json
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
        path = Path(audio_path)
        container = CONTAINER_BY_EXT.get(path.suffix.lower(), "MP3")
        content = base64.b64encode(path.read_bytes()).decode()
        headers = {
            "Authorization": f"Api-Key {credentials.api_key}",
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
            try:
                data = self._parse_stream(result.text)
            except json.JSONDecodeError as exc:
                raise ProviderError(f"Yandex вернул невалидный JSON: {exc}") from exc
            if not data:
                return None
            payload = data[0] if len(data) == 1 else data
            if isinstance(payload, dict) and payload.get("done") is False:
                return None
            text = self._extract_text(payload)
            if text is None:
                return None
            return Transcript(text=text, raw=payload if isinstance(payload, dict) else {"chunks": data})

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
    def _parse_stream(body: str) -> list:
        body = (body or "").strip()
        if not body:
            return []
        try:
            parsed = json.loads(body)
            return parsed if isinstance(parsed, list) else [parsed]
        except json.JSONDecodeError:
            pass
        chunks: list = []
        decoder = json.JSONDecoder()
        idx = 0
        length = len(body)
        while idx < length:
            while idx < length and body[idx].isspace():
                idx += 1
            if idx >= length:
                break
            obj, end = decoder.raw_decode(body, idx)
            chunks.append(obj)
            idx = end
        return chunks

    @staticmethod
    def _first_alt_text(container) -> str | None:
        if not isinstance(container, dict):
            return None
        alternatives = container.get("alternatives") or []
        if alternatives and alternatives[0].get("text"):
            return alternatives[0]["text"]
        return None

    @classmethod
    def _extract_text(cls, data) -> str | None:
        if isinstance(data, dict):
            if data.get("error"):
                raise ProviderError(str(data["error"]))
            items = data.get("result") or data.get("response") or data.get("chunks")
            if items is None:
                items = [data]
        elif isinstance(data, list):
            items = data
        else:
            return None

        finals: list[str] = []
        refinements: list[str] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            final_text = cls._first_alt_text(item.get("final"))
            if final_text:
                finals.append(final_text)
            refinement = item.get("finalRefinement") or {}
            if isinstance(refinement, dict):
                refined = cls._first_alt_text(refinement.get("normalizedText"))
                if refined:
                    refinements.append(refined)
            if not item.get("final") and not item.get("finalRefinement"):
                nested = item.get("result") or item
                nested_text = cls._first_alt_text(nested)
                if nested_text:
                    finals.append(nested_text)
        texts = refinements or finals
        if texts:
            return " ".join(texts).strip()
        return None
