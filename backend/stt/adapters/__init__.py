from stt.adapters.base import Adapter
from stt.adapters.nexara import NexaraAdapter
from stt.adapters.palatine import PalatineAdapter
from stt.adapters.routerai import RouterAIAdapter
from stt.adapters.shopot import ShopotAdapter
from stt.adapters.yandex import YandexAdapter
from stt.catalog import get_engine
from stt.exceptions import ProviderError


def get_adapter(engine_id: str) -> Adapter:
    engine = get_engine(engine_id)
    if not engine:
        raise ProviderError(f"Неизвестный движок {engine_id}")
    provider = engine["provider"]
    if provider == "yandex":
        return YandexAdapter()
    if provider == "shopot":
        return ShopotAdapter()
    if provider == "nexara":
        return NexaraAdapter()
    if provider == "palatine":
        return PalatineAdapter()
    if provider == "routerai":
        return RouterAIAdapter(model=engine["model"])
    raise ProviderError(f"Нет адаптера для {provider}")
