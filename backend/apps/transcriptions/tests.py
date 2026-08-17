from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile

from apps.credentials.models import ProviderCredential
from apps.transcriptions.models import AudioFile, Comparison
from stt.adapters.base import Transcript
from stt.exceptions import ProviderError, ProviderTimeout
from stt.highlight import highlight_texts


def _audio():
    return SimpleUploadedFile("sample.mp3", b"ID3fakeaudio", content_type="audio/mpeg")


def test_audio_size_limit(auth_client, settings):
    settings.AUDIO_MAX_BYTES = 10
    response = auth_client.post("/api/audio/", {"file": _audio()}, format="multipart")
    assert response.status_code == 400


def test_highlight_two_texts():
    tokens = highlight_texts(["привет мир", "привет всем"])
    assert [item["tag"] for item in tokens[0]] == ["green", "red"]
    assert [item["tag"] for item in tokens[1]] == ["green", "red"]


def test_highlight_three_texts_all_colors():
    tokens = highlight_texts(["один два три", "один два четыре", "один пять три"])
    first = {item["text"]: item["tag"] for item in tokens[0]}
    assert first["один"] == "green"
    assert first["два"] == "yellow"
    assert first["три"] == "yellow"


def test_public_ratings_hide_filenames(auth_client, user):
    cred = ProviderCredential(user=user, provider="nexara")
    cred.set_api_key("key-0001")
    cred.set_extra({})
    cred.save()
    upload = auth_client.post("/api/audio/", {"file": _audio()}, format="multipart")
    audio_id = upload.data["id"]

    with patch("apps.transcriptions.tasks.get_adapter") as mocked:
        mocked.return_value.transcribe.return_value = Transcript(text="привет мир", raw={"ok": True})
        created = auth_client.post(
            "/api/comparisons/",
            {"audio_id": audio_id, "engine_ids": ["nexara"]},
            format="json",
        )
    assert created.status_code == 201
    result_id = created.data["results"][0]["id"]
    score = auth_client.post(
        f"/api/comparisons/{created.data['id']}/results/{result_id}/score/",
        {"score": 8},
        format="json",
    )
    assert score.status_code == 200

    public = auth_client.get("/api/ratings/public/")
    assert public.status_code == 200
    blob = str(public.data)
    assert "sample.mp3" not in blob
    assert public.data["items"][0]["engine_id"] == "nexara"
    assert float(public.data["items"][0]["avg_score"]) == 8


def test_poll_timeout_sets_status(auth_client, user):
    cred = ProviderCredential(user=user, provider="shopot")
    cred.set_api_key("key-0001")
    cred.set_extra({})
    cred.save()
    upload = auth_client.post("/api/audio/", {"file": _audio()}, format="multipart")

    with patch("apps.transcriptions.tasks.get_adapter") as mocked:
        mocked.return_value.transcribe.side_effect = ProviderTimeout("timeout")
        created = auth_client.post(
            "/api/comparisons/",
            {"audio_id": upload.data["id"], "engine_ids": ["shopot"]},
            format="json",
        )
    result = created.data["results"][0]
    assert result["status"] == "timeout"
    comparison = Comparison.objects.get(pk=created.data["id"])
    comparison.refresh_status()
    assert comparison.status == Comparison.Status.FAILED


def test_provider_4xx_no_retry_failed(auth_client, user):
    cred = ProviderCredential(user=user, provider="palatine")
    cred.set_api_key("key-0001")
    cred.set_extra({})
    cred.save()
    upload = auth_client.post("/api/audio/", {"file": _audio()}, format="multipart")
    with patch("apps.transcriptions.tasks.get_adapter") as mocked:
        mocked.return_value.transcribe.side_effect = ProviderError("bad key", status_code=403)
        created = auth_client.post(
            "/api/comparisons/",
            {"audio_id": upload.data["id"], "engine_ids": ["palatine"]},
            format="json",
        )
    assert created.data["results"][0]["status"] == "failed"


def test_audio_file_deleted_after_all_engines(auth_client, user):
    cred = ProviderCredential(user=user, provider="nexara")
    cred.set_api_key("key-0001")
    cred.set_extra({})
    cred.save()
    upload = auth_client.post("/api/audio/", {"file": _audio()}, format="multipart")
    audio = AudioFile.objects.get(pk=upload.data["id"])
    stored_name = audio.file.name
    storage = audio.file.storage
    assert storage.exists(stored_name)

    with patch("apps.transcriptions.tasks.get_adapter") as mocked:
        mocked.return_value.transcribe.return_value = Transcript(text="готово", raw={})
        created = auth_client.post(
            "/api/comparisons/",
            {"audio_id": audio.id, "engine_ids": ["nexara"]},
            format="json",
        )
    assert created.status_code == 201
    audio.refresh_from_db()
    assert audio.original_name == "sample.mp3"
    assert not audio.file
    assert not storage.exists(stored_name)
    detail = auth_client.get(f"/api/comparisons/{created.data['id']}/")
    assert detail.data["results"][0]["duration_ms"] is not None
    ratings = auth_client.get("/api/ratings/me/")
    assert ratings.data["rows"][0]["audio_name"] == "sample.mp3"
    assert ratings.data["rows"][0]["comparison_id"] == created.data["id"]
