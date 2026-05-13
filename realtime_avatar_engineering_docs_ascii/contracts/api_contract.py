# app/schemas/api_contract.py
# 实时语音对话数字人后端 Pydantic Schema v1.0

from __future__ import annotations

from typing import Any, Generic, Literal, TypeVar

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
EventType = Literal[
    "session.status_changed",
    "transcript.partial",
    "transcript.final",
    "assistant.final",
    "error",
]


class ApiError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: dict[str, Any] | None = None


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
    voice_id: str | None = None
    language: Literal["zh-CN"] = "zh-CN"
    llm_provider: str = "provider_builtin"
    stt_mode: SttMode = "provider"
    conversation_id: str | None = None
    metadata: dict[str, Any] | None = None


class SdkConnection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vendor: str
    init_payload: dict[str, Any]


class IceServer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    urls: list[str]
    username: str | None = None
    credential: str | None = None


class WebrtcConnection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    signaling_url: str
    ice_servers: list[IceServer] = Field(default_factory=list)
    offer: dict[str, Any] | None = None


class IframeConnection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str


class DigitalHumanConnection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: ConnectionMode
    client_token: str
    expires_at: str
    sdk: SdkConnection | None = None
    webrtc: WebrtcConnection | None = None
    iframe: IframeConnection | None = None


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
    ended_at: str | None = None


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


class SaveMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    turn_id: str
    role: MessageRole
    content: str
    source: MessageSource
    is_final: bool = True
    provider_event_id: str | None = None
    started_at: str | None = None
    ended_at: str | None = None
    metadata: dict[str, Any] | None = None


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
    next_cursor: str | None = None


class ConversationListItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    title: str
    status: ConversationStatus
    last_message: str | None = None
    created_at: str
    updated_at: str


class ConversationListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[ConversationListItem]
    has_more: bool
    next_cursor: str | None = None


class SessionStatusChangedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_status: RealtimeSessionStatus = Field(alias="from")
    to: RealtimeSessionStatus


class SessionStatusChangedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    type: Literal["session.status_changed"] = "session.status_changed"
    session_id: str
    conversation_id: str
    timestamp: str
    payload: SessionStatusChangedPayload


class TranscriptPartialPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    turn_id: str
    role: Literal["user"] = "user"
    text: str
    source: MessageSource
    is_final: Literal[False] = False


class TranscriptPartialEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    type: Literal["transcript.partial"] = "transcript.partial"
    session_id: str
    conversation_id: str
    timestamp: str
    payload: TranscriptPartialPayload


class TranscriptFinalPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    turn_id: str
    role: Literal["user"] = "user"
    text: str
    source: MessageSource
    is_final: Literal[True] = True
    confidence: float | None = None


class TranscriptFinalEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    type: Literal["transcript.final"] = "transcript.final"
    session_id: str
    conversation_id: str
    timestamp: str
    payload: TranscriptFinalPayload


class AssistantFinalPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    turn_id: str
    role: Literal["assistant"] = "assistant"
    text: str
    source: MessageSource
    is_final: Literal[True] = True


class AssistantFinalEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    type: Literal["assistant.final"] = "assistant.final"
    session_id: str
    conversation_id: str
    timestamp: str
    payload: AssistantFinalPayload


class ErrorEventPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: dict[str, Any] | None = None


class ErrorEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    type: Literal["error"] = "error"
    session_id: str
    conversation_id: str
    timestamp: str
    payload: ErrorEventPayload


class AudioFormat(BaseModel):
    model_config = ConfigDict(extra="forbid")

    encoding: Literal["pcm_s16le"] = "pcm_s16le"
    sample_rate: Literal[16000] = 16000
    channels: Literal[1] = 1


class SttStartEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["stt.start"] = "stt.start"
    session_id: str
    conversation_id: str
    turn_id: str
    language: Literal["zh-CN"] = "zh-CN"
    audio_format: AudioFormat


class SttStopEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["stt.stop"] = "stt.stop"
    session_id: str
    turn_id: str


class SttTranscriptPartial(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["transcript.partial"] = "transcript.partial"
    session_id: str
    conversation_id: str
    turn_id: str
    text: str
    is_final: Literal[False] = False
    timestamp: str


class SttTranscriptFinal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["transcript.final"] = "transcript.final"
    session_id: str
    conversation_id: str
    turn_id: str
    text: str
    is_final: Literal[True] = True
    confidence: float | None = None
    timestamp: str


class DigitalHumanProviderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    enabled: bool
    connection_modes: list[ConnectionMode]
    default_avatar_id: str | None = None
    default_voice_id: str | None = None
    supports_transcript: bool
    supports_interrupt: bool
    supports_chinese: bool


class LlmProviderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    enabled: bool
    default_model: str | None = None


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
    base_url: str | None = None
    default_avatar_id: str | None = None
    default_voice_id: str | None = None
    enabled: bool


class SaveProviderConfigResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider_type: ProviderType
    provider: str
    enabled: bool
    updated_at: str


class ClientEventLogRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str | None = None
    conversation_id: str | None = None
    event_type: str
    event_name: str
    payload: dict[str, Any] | None = None
    occurred_at: str


class ClientEventLogResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    logged: Literal[True] = True


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"] = "ok"
    service: Literal["realtime-avatar-backend"] = "realtime-avatar-backend"
    version: str
    time: str
