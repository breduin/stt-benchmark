from pathlib import Path
from unittest.mock import Mock, patch

from stt.adapters.palatine import PalatineAdapter
from stt.adapters.routerai import RouterAIAdapter
from stt.adapters.shopot import ShopotAdapter
from stt.adapters.yandex import YandexAdapter
from stt.adapters.base import Credentials
from stt.http import request_with_retry


def test_entrypoint_celery_skips_migrate():
    text = Path("entrypoint.sh").read_text(encoding="utf-8")
    assert "RUN_MIGRATIONS" in text
    assert "migrate" in text


def test_http_retries_on_429():
    responses = [
        Mock(status_code=429, text="wait"),
        Mock(status_code=200, text="ok"),
    ]
    with patch("stt.http.httpx.request", side_effect=responses) as mocked:
        with patch("stt.http.time.sleep"):
            result = request_with_retry("GET", "https://example.com")
    assert result.status_code == 200
    assert mocked.call_count == 2


def test_http_does_not_retry_403():
    response = Mock(status_code=403, text="no")
    with patch("stt.http.httpx.request", return_value=response) as mocked:
        result = request_with_retry("GET", "https://example.com")
    assert result.status_code == 403
    assert mocked.call_count == 1


def test_routerai_parses_text(tmp_path):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"data")
    payload = Mock(status_code=200)
    payload.json.return_value = {"text": "привет"}
    with patch("stt.adapters.routerai.request_with_retry", return_value=payload):
        result = RouterAIAdapter("qwen/qwen3-asr-0.6b").transcribe(
            str(audio), Credentials(api_key="k")
        )
    assert result.text == "привет"


def test_yandex_parses_operation(tmp_path):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"data")
    created = Mock(status_code=200)
    created.json.return_value = {"id": "op-1"}
    done = Mock(status_code=200)
    done.text = '{"done": true, "result": [{"final": {"alternatives": [{"text": "текст яндекса"}]}}]}'
    with patch("stt.adapters.yandex.request_with_retry", side_effect=[created, done]):
        result = YandexAdapter().transcribe(str(audio), Credentials(api_key="k"))
    assert "текст яндекса" in result.text


def test_yandex_parses_ndjson_stream(tmp_path):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"data")
    created = Mock(status_code=200)
    created.json.return_value = {"id": "op-1"}
    done = Mock(status_code=200)
    done.text = (
        '{"result": {"sessionUuid": {"uuid": "1"}, "final": {"alternatives": [{"text": "сырой"}]}}}\n'
        '{"result": {"sessionUuid": {"uuid": "1"}, "finalRefinement": {"normalizedText": {"alternatives": [{"text": "нормализованный"}]}}}}\n'
    )
    with patch("stt.adapters.yandex.request_with_retry", side_effect=[created, done]):
        result = YandexAdapter().transcribe(str(audio), Credentials(api_key="k"))
    assert result.text == "нормализованный"


def test_yandex_parses_pretty_printed_stream(tmp_path):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"data")
    created = Mock(status_code=200)
    created.json.return_value = {"id": "op-1"}
    done = Mock(status_code=200)
    done.text = """{
 "result": {
    "sessionUuid": {"uuid": "1"},
    "final": {"alternatives": [{"text": "сырой"}]}
 }
}
{
 "result": {
    "sessionUuid": {"uuid": "1"},
    "finalRefinement": {"normalizedText": {"alternatives": [{"text": "нормализованный"}]}}
 }
}
"""
    with patch("stt.adapters.yandex.request_with_retry", side_effect=[created, done]):
        result = YandexAdapter().transcribe(str(audio), Credentials(api_key="k"))
    assert result.text == "нормализованный"


def test_shopot_plain_text(tmp_path):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"data")
    created = Mock(status_code=200)
    created.json.return_value = {"id": "job-1"}
    status = Mock(status_code=200, text="готовый текст", headers={"content-type": "text/plain"})
    with patch("stt.adapters.shopot.request_with_retry", side_effect=[created, status]):
        result = ShopotAdapter().transcribe(str(audio), Credentials(api_key="k"))
    assert result.text == "готовый текст"


def test_shopot_plain_text_empty_but_completed(tmp_path):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"data")
    created = Mock(status_code=200)
    created.json.return_value = {"id": "job-1"}
    plain_text = Mock(status_code=200, text="", headers={"content-type": "text/plain"})
    status = Mock(status_code=200)
    status.content = b"{}"
    status.json.return_value = {"status": "COMPLETED", "output": {"list": []}}
    with patch("stt.adapters.shopot.request_with_retry", side_effect=[created, plain_text, status]):
        result = ShopotAdapter().transcribe(str(audio), Credentials(api_key="k"))
    assert result.text == ""


def test_palatine_success(tmp_path):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"data")
    created = Mock(status_code=200)
    created.json.return_value = {"task_id": "t-1"}
    ready = Mock(status_code=200)
    ready.json.return_value = {"status": "success", "data": {"text": "палатин"}}
    done = Mock(status_code=200)
    with patch("stt.adapters.palatine.request_with_retry", side_effect=[created, ready, done]):
        result = PalatineAdapter().transcribe(str(audio), Credentials(api_key="k"))
    assert result.text == "палатин"
