from __future__ import annotations

from pathlib import Path

from stt.adapters.base import Credentials, Transcript
from stt.adapters.poll import poll_until
from stt.exceptions import ProviderError
from stt.http import request_with_retry

CREATE_URL = "https://api.shopot.ai/v1/transcribe"
STATUS_URL = "https://api.shopot.ai/v1/status/{id}"
DONE = {"COMPLETED", "TRANSCRIBED", "WEBHOOK_DELIVERED"}
FAILED = {"FAILED"}


class ShopotAdapter:
    def transcribe(self, audio_path: str, credentials: Credentials) -> Transcript:
        headers = {"Authorization": f"Bearer {credentials.api_key}"}
        path = Path(audio_path)
        with path.open("rb") as handle:
            response = request_with_retry(
                "POST",
                CREATE_URL,
                headers=headers,
                files={"file": (path.name, handle)},
                data={"disable_diarization": "true", "language": "ru", "modifier": "plain_text"},
                timeout=120,
            )
        if response.status_code >= 400:
            raise ProviderError(response.text[:500], status_code=response.status_code)
        payload = response.json()
        job_id = payload.get("id")
        if not job_id:
            raise ProviderError("Shopot не вернул id задачи")

        def _status_payload() -> dict:
            status_json = request_with_retry(
                "GET",
                STATUS_URL.format(id=job_id),
                headers=headers,
                timeout=60,
            )
            return status_json.json() if status_json.content else {}

        def _check():
            result = request_with_retry(
                "GET",
                f"{STATUS_URL.format(id=job_id)}/plain_text",
                headers=headers,
                timeout=60,
            )
            if result.status_code == 409:
                return None
            if result.status_code >= 400:
                data = _status_payload()
                status = str(data.get("transcription_status") or data.get("status") or "")
                if status in FAILED:
                    raise ProviderError(str(data.get("error") or data), status_code=result.status_code)
                if status not in DONE and result.status_code in {404, 409, 425}:
                    return None
                raise ProviderError(result.text[:500], status_code=result.status_code)
            content_type = result.headers.get("content-type", "")
            if "application/json" in content_type:
                data = result.json()
                status = str(data.get("transcription_status") or data.get("status") or "")
                if status in FAILED:
                    raise ProviderError(str(data.get("error") or data))
                if status not in DONE and status:
                    return None
                text = _extract_shopot_text(data)
                if text is None:
                    if status in DONE:
                        return Transcript(text="", raw=data if isinstance(data, dict) else {})
                    return None
                return Transcript(text=text, raw=data if isinstance(data, dict) else {"text": text})
            text = result.text.strip()
            if not text:
                data = _status_payload()
                status = str(data.get("transcription_status") or data.get("status") or "")
                if status in FAILED:
                    raise ProviderError(str(data.get("error") or data))
                if status in DONE:
                    return Transcript(text="", raw=data if isinstance(data, dict) else {})
                return None
            return Transcript(text=text, raw={"text": text})

        return poll_until(_check)


def _extract_shopot_text(data: dict) -> str | None:
    if isinstance(data.get("output"), str):
        return data["output"]
    output = data.get("output") or {}
    if isinstance(output, dict):
        if output.get("text"):
            return output["text"]
        items = output.get("list") or []
        if items:
            return " ".join(str(item.get("text", "")).strip() for item in items if item.get("text")).strip()
    if data.get("text"):
        return data["text"]
    return None
