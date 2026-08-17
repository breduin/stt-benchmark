import json

from cryptography.fernet import Fernet
from django.conf import settings


def _fernet() -> Fernet:
    key = settings.FERNET_KEY
    if not key:
        raise RuntimeError("FERNET_KEY is not set")
    if isinstance(key, str):
        key = key.encode()
    return Fernet(key)


def encrypt_str(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt_str(value: str) -> str:
    return _fernet().decrypt(value.encode()).decode()


def encrypt_json(data: dict) -> str:
    return encrypt_str(json.dumps(data, ensure_ascii=False))


def decrypt_json(value: str) -> dict:
    if not value:
        return {}
    return json.loads(decrypt_str(value))


def mask_secret(secret: str) -> str:
    if len(secret) < 4:
        return "****"
    return f"****{secret[-4:]}"
