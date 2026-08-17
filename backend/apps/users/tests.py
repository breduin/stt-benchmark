from django.contrib.auth import get_user_model


def test_register_and_login(api_client):
    response = api_client.post(
        "/api/auth/users/",
        {"email": "new@example.com", "password": "Passw0rd!pass"},
        format="json",
        HTTP_ORIGIN="http://localhost:5173",
    )
    assert response.status_code == 201
    assert "username" not in response.data
    assert response.data["email"] == "new@example.com"
    assert response["Content-Type"].startswith("application/json")

    token = api_client.post(
        "/api/auth/jwt/create/",
        {"email": "new@example.com", "password": "Passw0rd!pass"},
        format="json",
    )
    assert token.status_code == 200
    assert "access" in token.data

    me = api_client.get(
        "/api/auth/users/me/",
        HTTP_AUTHORIZATION=f"Bearer {token.data['access']}",
    )
    assert me.status_code == 200
    assert me.data["email"] == "new@example.com"


def test_user_model_has_email_as_username(db):
    user = get_user_model().objects.create_user(email="a@b.c", password="Passw0rd!pass")
    assert user.USERNAME_FIELD == "email"
    assert not hasattr(user, "username") or "username" not in {f.name for f in user._meta.fields}
