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

STREAM_KEYS = {
    "final",
    "finalRefinement",
    "final_refinement",
    "partial",
    "sessionUuid",
    "session_uuid",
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
        request_payload = {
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
        response = request_with_retry(
            "POST", RECOGNIZE_URL, headers=headers, json=request_payload, timeout=120
        )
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
            text = self._extract_text(data)
            if text is None:
                raise ProviderError("Yandex не вернул текст распознавания")
            raw = data[0] if len(data) == 1 and isinstance(data[0], dict) else {"chunks": data}
            return Transcript(text=text, raw=raw)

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
    def _unwrap_items(cls, data) -> list[dict]:
        if isinstance(data, list):
            items: list[dict] = []
            for item in data:
                items.extend(cls._unwrap_items(item))
            return items
        if not isinstance(data, dict):
            return []
        inner = data.get("result")
        if inner is None:
            inner = data.get("response")
        if isinstance(inner, list):
            return cls._unwrap_items(inner)
        if isinstance(inner, dict) and STREAM_KEYS.intersection(inner):
            return [inner]
        chunks = data.get("chunks")
        if isinstance(chunks, list):
            return cls._unwrap_items(chunks)
        return [data]

    @classmethod
    def _extract_text(cls, data) -> str | None:
        if isinstance(data, dict) and data.get("error"):
            raise ProviderError(str(data["error"]))
        finals: list[str] = []
        refinements: list[str] = []
        partials: list[str] = []
        for item in cls._unwrap_items(data):
            final_text = cls._first_alt_text(item.get("final"))
            if final_text:
                finals.append(final_text)
            refinement = item.get("finalRefinement") or item.get("final_refinement") or {}
            if isinstance(refinement, dict):
                refined = cls._first_alt_text(
                    refinement.get("normalizedText") or refinement.get("normalized_text")
                )
                if refined:
                    refinements.append(refined)
            partial_text = cls._first_alt_text(item.get("partial"))
            if partial_text:
                partials.append(partial_text)
        texts = refinements or finals or partials[-1:]
        if texts:
            return " ".join(texts).strip()
        return None
