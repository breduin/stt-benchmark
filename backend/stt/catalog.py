import json
from functools import lru_cache
from pathlib import Path

CATALOG_PATH = Path(__file__).resolve().parent / "catalog.json"


@lru_cache
def load_catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def get_engines() -> list[dict]:
    return load_catalog()["engines"]


def get_providers() -> list[dict]:
    return load_catalog()["providers"]


def get_engine(engine_id: str) -> dict | None:
    for engine in get_engines():
        if engine["id"] == engine_id:
            return engine
    return None


def get_provider(provider_id: str) -> dict | None:
    for provider in get_providers():
        if provider["id"] == provider_id:
            return provider
    return None
