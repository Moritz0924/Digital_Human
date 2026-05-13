from __future__ import annotations

from typing import Any, Dict, Generic, Literal, Optional, TypeVar, Union

from pydantic import BaseModel, ConfigDict, Field


T = TypeVar("T")

RealtimeSessionStatus = Literal[
    "creating",
    "connecting",
    "connected",
    "listening",
    "transcribing",
    "thinking",
    "speaking",
    "interrupted",
    "closed",
    "failed",
]

MessageRole = Literal["user", "assistant", "system"]

MessageSource = Literal[
    "speech_transcript",
    "browser_speech_recognition",
    "provider_transcript",
    "backend_stt",
    "llm",
    "digital_human",
    "manual_input",
]

SttMode = Literal["provider", "browser", "backend"]
ConnectionMode = Literal["sdk", "webrtc", "iframe"]
ConversationStatus = Literal["active", "closed"]
ProviderType = Literal["digital_human", "llm", "stt"]


class ApiError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: Optional[Dict[str, Any]] = None


class ApiSuccessResponse(BaseModel, Generic[T]):
    model_config = ConfigDict(extra="forbid")

    success: Literal[True] = True
    request_id: str
    data: T


class ApiErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    success: Literal[False] = False
    request_id: str
    error: ApiError


class CreateRealtimeSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    avatar_id: str
    voice_id: Optional[str] = None
    language: Literal["zh-CN"] = "zh-CN"
    llm_provider: str = "provider_builtin"
    stt_mode: SttMode = "provider"
    conversation_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class SdkConnection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vendor: str
    init_payload: dict[str, Any]


class IceServer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    urls: list[str]
    username: Optional[str] = None
    credential: Optional[str] = None


class WebrtcConnection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    signaling_url: str
    ice_servers: list[IceServer] = Field(default_factory=list)
    offer: Optional[Dict[str, Any]] = None


class IframeConnection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str


class DigitalHumanConnection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: ConnectionMode
    client_token: str
    expires_at: str
    sdk: Optional[SdkConnection] = None
    webrtc: Optional[WebrtcConnection] = None
    iframe: Optional[IframeConnection] = None


class CreateRealtimeSessionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    conversation_id: str
    provider: str
    provider_session_id: str
    status: RealtimeSessionStatus
    stt_mode: SttMode
    connection: DigitalHumanConnection
    created_at: str


class RealtimeSessionDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    conversation_id: str
    provider: str
    provider_session_id: str
    status: RealtimeSessionStatus
    started_at: str
    last_active_at: str
    ended_at: Optional[str] = None
    provider_raw_status: Optional[Union[int, str]] = None
    fail_reason: Optional[str] = None


class CloseRealtimeSessionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    status: Literal["closed"]
    ended_at: str


class InterruptRealtimeSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = "user_interrupt"


class InterruptRealtimeSessionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    status: Literal["interrupted"] = "interrupted"


class SpeakRealtimeSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    interrupt: bool = True
    voice_id: Optional[str] = None
    speech_rate: Optional[int] = None
    pitch_rate: Optional[int] = None
    volume: Optional[int] = None


class SpeakRealtimeSessionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    provider_session_id: str
    drive_id: str
    status: Literal["speaking"] = "speaking"
    provider_payload: Optional[Dict[str, Any]] = None


class RealtimeDriveStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    provider_session_id: str
    drive_id: str
    status: str
    video_url: Optional[str] = None
    video_urls: list[str] = Field(default_factory=list)
    provider_raw_status: Optional[Union[int, str]] = None
    fail_reason: Optional[str] = None
    provider_payload: Optional[Dict[str, Any]] = None


class SaveMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    turn_id: str
    role: MessageRole
    content: str
    source: MessageSource
    is_final: bool = True
    provider_event_id: Optional[str] = None
    started_at: Optional[str] = None
    ended_at: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class SaveMessageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: str
    conversation_id: str
    session_id: str
    turn_id: str
    created_at: str


class ConversationMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: str
    session_id: str
    turn_id: str
    role: MessageRole
    content: str
    source: MessageSource
    is_final: bool
    created_at: str


class ConversationDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    title: str
    status: ConversationStatus
    created_at: str
    updated_at: str
    messages: list[ConversationMessage]
    has_more: bool
    next_cursor: Optional[str] = None


class ConversationListItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    title: str
    status: ConversationStatus
    last_message: Optional[str] = None
    created_at: str
    updated_at: str


class ConversationListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[ConversationListItem]
    has_more: bool
    next_cursor: Optional[str] = None


class DigitalHumanProviderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    enabled: bool
    connection_modes: list[ConnectionMode]
    default_avatar_id: Optional[str] = None
    default_voice_id: Optional[str] = None
    supports_transcript: bool
    supports_interrupt: bool
    supports_chinese: bool


class LlmProviderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    enabled: bool
    default_model: Optional[str] = None


class SttProviderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: SttMode
    enabled: bool


class ProviderConfigResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    digital_human: list[DigitalHumanProviderConfig]
    llm: list[LlmProviderConfig]
    stt: list[SttProviderConfig]


class SaveProviderConfigRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider_type: ProviderType
    provider: str
    api_key: str
    base_url: Optional[str] = None
    default_avatar_id: Optional[str] = None
    default_voice_id: Optional[str] = None
    enabled: bool


class SaveProviderConfigResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider_type: ProviderType
    provider: str
    enabled: bool
    updated_at: str


class ClientEventLogRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: Optional[str] = None
    conversation_id: Optional[str] = None
    event_type: str
    event_name: str
    payload: Optional[Dict[str, Any]] = None
    occurred_at: str


class ClientEventLogResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    logged: Literal[True] = True


class STTRecognizeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    confidence: Optional[float] = None
    duration_ms: Optional[int] = None
    provider: str
    language: str


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"] = "ok"
    service: Literal["realtime-avatar-backend"] = "realtime-avatar-backend"
    version: str
    time: str
