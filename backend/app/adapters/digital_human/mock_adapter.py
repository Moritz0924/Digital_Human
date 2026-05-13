from __future__ import annotations

from uuid import uuid4
from typing import Optional

from app.adapters.digital_human.base import DigitalHumanAdapter, ProviderDriveResult, ProviderSession, ProviderSessionStatus
from app.core.errors import ApiException
from app.core.settings import settings
from app.core.time import utc_after_iso
from app.schemas.api_contract import DigitalHumanConnection, IframeConnection


class MockDigitalHumanAdapter(DigitalHumanAdapter):
    provider = "mock"

    async def create_session(
        self,
        avatar_id: str,
        voice_id: Optional[str],
        language: str,
        llm_provider: str,
        metadata: Optional[dict] = None,
    ) -> ProviderSession:
        if settings.mock_force_create_session_failed:
            raise ApiException(
                code="PROVIDER_SESSION_CREATE_FAILED",
                message="Mock provider was configured to fail session creation.",
                status_code=502,
                details={"provider": self.provider},
            )
        if settings.mock_force_connection_failed:
            raise ApiException(
                code="PROVIDER_CONNECTION_FAILED",
                message="Mock provider was configured to fail digital human connection.",
                status_code=502,
                details={"provider": self.provider},
            )

        provider_session_id = f"mock_provider_{uuid4().hex}"
        connection = DigitalHumanConnection(
            mode="iframe",
            client_token=f"mock_client_{uuid4().hex}",
            expires_at=utc_after_iso(30 * 60),
            sdk=None,
            webrtc=None,
            iframe=IframeConnection(url="about:blank"),
        )
        return ProviderSession(
            provider_session_id=provider_session_id,
            status="connecting",
            connection=connection,
        )

    async def close_session(self, provider_session_id: str) -> None:
        return None

    async def interrupt(self, provider_session_id: str, reason: str) -> None:
        return None

    async def get_session_status(self, provider_session_id: str) -> ProviderSessionStatus:
        return ProviderSessionStatus(
            provider_session_id=provider_session_id,
            status="connected",
            raw_status="mock_connected",
        )

    async def speak_text(
        self,
        provider_session_id: str,
        text: str,
        voice_id: Optional[str] = None,
        interrupt: bool = True,
        speech_rate: Optional[int] = None,
        pitch_rate: Optional[int] = None,
        volume: Optional[int] = None,
    ) -> ProviderDriveResult:
        return ProviderDriveResult(
            drive_id=f"mock_drive_{uuid4().hex}",
            status="speaking",
        )
