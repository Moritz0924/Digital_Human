from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from app.schemas.api_contract import DigitalHumanConnection


@dataclass(frozen=True)
class ProviderSession:
    provider_session_id: str
    status: str
    connection: DigitalHumanConnection


@dataclass(frozen=True)
class ProviderSessionStatus:
    provider_session_id: str
    status: str
    raw_status: int | str | None = None
    fail_reason: str | None = None


@dataclass(frozen=True)
class ProviderDriveResult:
    drive_id: str
    status: str
    payload: dict | None = None


@dataclass(frozen=True)
class ProviderDriveStatus:
    drive_id: str
    status: str
    video_url: str | None = None
    video_urls: list[str] | None = None
    raw_status: int | str | None = None
    fail_reason: str | None = None
    payload: dict | None = None


class DigitalHumanAdapter(ABC):
    provider: str

    @abstractmethod
    async def create_session(
        self,
        avatar_id: str,
        voice_id: Optional[str],
        language: str,
        llm_provider: str,
        metadata: Optional[dict] = None,
    ) -> ProviderSession:
        raise NotImplementedError

    @abstractmethod
    async def close_session(self, provider_session_id: str) -> None:
        raise NotImplementedError

    async def interrupt(self, provider_session_id: str, reason: str) -> None:
        raise NotImplementedError

    async def get_session_status(self, provider_session_id: str) -> ProviderSessionStatus:
        raise NotImplementedError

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
        raise NotImplementedError

    async def get_drive_status(self, provider_session_id: str, drive_id: str) -> ProviderDriveStatus:
        raise NotImplementedError
