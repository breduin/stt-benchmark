from stt.crypto import decrypt_str, encrypt_str, mask_secret


def test_engines_public(api_client):
    response = api_client.get("/api/engines/")
    assert response.status_code == 200
    ids = {item["id"] for item in response.data["engines"]}
    assert "yandex" in ids
    assert "routerai:qwen/qwen3-asr-0.6b" in ids
    assert all("price_updated_at" in item for item in response.data["engines"])
    assert all("source_url" in item for item in response.data["engines"])
    assert not any("muse-spark" in item["id"] for item in response.data["engines"])


def test_credential_crud_masks_key(auth_client):
    created = auth_client.post(
        "/api/credentials/",
        {"provider": "nexara", "api_key": "secret-key-9876"},
        format="json",
    )
    assert created.status_code == 201
    assert created.data["masked_key"] == "****9876"
    assert "api_key" not in created.data
    assert "secret-key-9876" not in str(created.data)

    listed = auth_client.get("/api/credentials/")
    assert listed.data[0]["masked_key"] == "****9876"

    updated = auth_client.patch(
        "/api/credentials/nexara/",
        {"api_key": "new-secret-1111"},
        format="json",
    )
    assert updated.status_code == 200
    assert updated.data["masked_key"] == "****1111"

    deleted = auth_client.delete("/api/credentials/nexara/")
    assert deleted.status_code == 204
    assert auth_client.get("/api/credentials/").data == []


def test_yandex_saves_without_folder_id(auth_client):
    response = auth_client.post(
        "/api/credentials/",
        {"provider": "yandex", "api_key": "abc12345"},
        format="json",
    )
    assert response.status_code == 201
    assert response.data["provider"] == "yandex"


def test_encrypt_roundtrip():
    token = encrypt_str("hello")
    assert token != "hello"
    assert decrypt_str(token) == "hello"
    assert mask_secret("abcdef") == "****cdef"
