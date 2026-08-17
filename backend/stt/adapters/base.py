from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Credentials:
    api_key: str
    extra: dict = field(default_factory=dict)


@dataclass
class Transcript:
    text: str
    raw: dict


class Adapter(Protocol):
    def transcribe(self, audio_path: str, credentials: Credentials) -> Transcript: ...
