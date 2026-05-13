from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class STTResult:
    text: str
    confidence: Optional[float]
    provider: str
    duration_ms: Optional[int]


class STTClient(ABC):
    provider: str

    @abstractmethod
    async def recognize(self, audio_bytes: bytes, language: str = "zh-CN") -> STTResult:
        raise NotImplementedError
