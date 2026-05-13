from __future__ import annotations

from app.core.errors import ApiException
from app.core.settings import settings
from app.services.stt.base import STTClient
from app.services.stt.mock_stt_client import MockSTTClient


def get_stt_client(provider: str | None = None) -> STTClient:
    normalized_provider = (provider or settings.stt_provider or "mock").strip().lower()
    if normalized_provider == "mock":
        return MockSTTClient()

    raise ApiException(
        code="NOT_IMPLEMENTED",
        message="The configured STT provider is not implemented yet.",
        status_code=501,
        details={"provider": normalized_provider},
    )
