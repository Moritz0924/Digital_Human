from __future__ import annotations

from app.core.settings import settings
from app.services.stt.base import STTClient, STTResult


class MockSTTClient(STTClient):
    provider = "mock"

    async def recognize(self, audio_bytes: bytes, language: str = "zh-CN") -> STTResult:
        duration_ms = None
        if audio_bytes:
            # Rough demo-only estimate so the UI has a useful value to display.
            duration_ms = min(settings.stt_max_record_seconds * 1000, max(800, len(audio_bytes) // 16))

        return STTResult(
            text=settings.mock_stt_text,
            confidence=0.91,
            provider=self.provider,
            duration_ms=duration_ms,
        )
