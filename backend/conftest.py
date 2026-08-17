import os

import pytest
from rest_framework.test import APIClient

os.environ.setdefault("USE_SQLITE", "1")
os.environ.setdefault("CELERY_TASK_ALWAYS_EAGER", "1")
os.environ.setdefault("FERNET_KEY", "QQ2ske5QfqnbxtmYAfMyfteYDRE9BuTvIDUIZX2PfNE=")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-secret-key-must-be-at-least-32b")


@pytest.fixture(autouse=True)
def _db(db):
    pass


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user(
        email="user@example.com",
        password="Passw0rd!pass",
    )


@pytest.fixture
def other_user(django_user_model):
    return django_user_model.objects.create_user(
        email="other@example.com",
        password="Passw0rd!pass",
    )


@pytest.fixture
def auth_client(user):
    client = APIClient()
    response = client.post(
        "/api/auth/jwt/create/",
        {"email": "user@example.com", "password": "Passw0rd!pass"},
        format="json",
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
    return client
