// src/types/api.ts
// 实时语音对话数字人前端 API 类型定义 v1.0

export type ApiResponse<T> =
  | {
      success: true;
      request_id: string;
      data: T;
    }
  | {
      success: false;
      request_id: string;
      error: ApiError;
    };

export interface ApiError {
  code:
    | "VALIDATION_ERROR"
    | "SESSION_NOT_FOUND"
    | "CONVERSATION_NOT_FOUND"
    | "PROVIDER_NOT_CONFIGURED"
    | "PROVIDER_SESSION_CREATE_FAILED"
    | "PROVIDER_SESSION_CLOSE_FAILED"
    | "PROVIDER_CONNECTION_FAILED"
    | "MIC_PERMISSION_DENIED"
    | "TRANSCRIPT_SAVE_FAILED"
    | "MESSAGE_SAVE_FAILED"
    | "NOT_IMPLEMENTED"
    | "INTERNAL_ERROR"
    | string;
  message: string;
  details?: Record<string, unknown> | null;
}

export type RealtimeSessionStatus =
  | "creating"
  | "connecting"
  | "connected"
  | "listening"
  | "transcribing"
  | "thinking"
  | "speaking"
  | "interrupted"
  | "closed"
  | "failed";

export type MessageRole = "user" | "assistant" | "system";

export type MessageSource =
  | "speech_transcript"
  | "browser_speech_recognition"
  | "provider_transcript"
  | "backend_stt"
  | "llm"
  | "digital_human"
  | "manual_input";

export type SttMode = "provider" | "browser" | "backend";

export type DigitalHumanConnectionMode = "sdk" | "webrtc" | "iframe";

export type ConversationStatus = "active" | "closed";

export type EventType =
  | "session.status_changed"
  | "transcript.partial"
  | "transcript.final"
  | "assistant.final"
  | "error";

export interface CreateRealtimeSessionRequest {
  provider: string;
  avatar_id: string;
  voice_id?: string | null;
  language: "zh-CN";
  llm_provider: string;
  stt_mode: SttMode;
  conversation_id?: string | null;
  metadata?: Record<string, unknown> | null;
}

export interface CreateRealtimeSessionResponse {
  session_id: string;
  conversation_id: string;
  provider: string;
  provider_session_id: string;
  status: RealtimeSessionStatus;
  stt_mode: SttMode;
  connection: DigitalHumanConnection;
  created_at: string;
}

export interface DigitalHumanConnection {
  mode: DigitalHumanConnectionMode;
  client_token: string;
  expires_at: string;
  sdk: SdkConnection | null;
  webrtc: WebrtcConnection | null;
  iframe: IframeConnection | null;
}

export interface SdkConnection {
  vendor: string;
  init_payload: Record<string, unknown>;
}

export interface WebrtcConnection {
  signaling_url: string;
  ice_servers: IceServer[];
  offer?: Record<string, unknown> | null;
}

export interface IceServer {
  urls: string[];
  username?: string | null;
  credential?: string | null;
}

export interface IframeConnection {
  url: string;
}

export interface RealtimeSessionDetail {
  session_id: string;
  conversation_id: string;
  provider: string;
  provider_session_id: string;
  status: RealtimeSessionStatus;
  started_at: string;
  last_active_at: string;
  ended_at: string | null;
  provider_raw_status?: number | string | null;
  fail_reason?: string | null;
}

export interface CloseRealtimeSessionResponse {
  session_id: string;
  status: "closed";
  ended_at: string;
}

export interface InterruptRealtimeSessionRequest {
  reason: "user_interrupt" | string;
}

export interface InterruptRealtimeSessionResponse {
  session_id: string;
  status: "interrupted";
}

export interface SpeakTextRequest {
  text: string;
  interrupt?: boolean;
  voice_id?: string | null;
  speech_rate?: number;
  pitch_rate?: number;
  volume?: number;
}

export interface SpeakTextResponse {
  session_id: string;
  provider_session_id: string;
  drive_id: string;
  status: "speaking";
  provider_payload?: Record<string, unknown> | null;
}

export interface RealtimeDriveStatusResponse {
  session_id: string;
  provider_session_id: string;
  drive_id: string;
  status: string;
  video_url?: string | null;
  video_urls: string[];
  provider_raw_status?: number | string | null;
  fail_reason?: string | null;
  provider_payload?: Record<string, unknown> | null;
}

export interface SaveMessageRequest {
  session_id: string;
  turn_id: string;
  role: MessageRole;
  content: string;
  source: MessageSource;
  is_final: boolean;
  provider_event_id?: string | null;
  started_at?: string | null;
  ended_at?: string | null;
  metadata?: Record<string, unknown> | null;
}

export interface SaveMessageResponse {
  message_id: string;
  conversation_id: string;
  session_id: string;
  turn_id: string;
  created_at: string;
}

export interface ConversationDetail {
  conversation_id: string;
  title: string;
  status: ConversationStatus;
  created_at: string;
  updated_at: string;
  messages: ConversationMessage[];
  has_more: boolean;
  next_cursor: string | null;
}

export interface ConversationMessage {
  message_id: string;
  session_id: string;
  turn_id: string;
  role: MessageRole;
  content: string;
  source: MessageSource;
  is_final: boolean;
  created_at: string;
}

export interface ConversationListResponse {
  items: ConversationListItem[];
  has_more: boolean;
  next_cursor: string | null;
}

export interface ConversationListItem {
  conversation_id: string;
  title: string;
  status: ConversationStatus;
  last_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface RealtimeEventBase<TType extends EventType, TPayload> {
  event_id: string;
  type: TType;
  session_id: string;
  conversation_id: string;
  timestamp: string;
  payload: TPayload;
}

export type RealtimeEvent =
  | SessionStatusChangedEvent
  | TranscriptPartialEvent
  | TranscriptFinalEvent
  | AssistantFinalEvent
  | ErrorEvent;

export type SessionStatusChangedEvent = RealtimeEventBase<
  "session.status_changed",
  {
    from: RealtimeSessionStatus;
    to: RealtimeSessionStatus;
  }
>;

export type TranscriptPartialEvent = RealtimeEventBase<
  "transcript.partial",
  {
    turn_id: string;
    role: "user";
    text: string;
    source: MessageSource;
    is_final: false;
  }
>;

export type TranscriptFinalEvent = RealtimeEventBase<
  "transcript.final",
  {
    turn_id: string;
    role: "user";
    text: string;
    source: MessageSource;
    is_final: true;
    confidence?: number | null;
  }
>;

export type AssistantFinalEvent = RealtimeEventBase<
  "assistant.final",
  {
    turn_id: string;
    role: "assistant";
    text: string;
    source: MessageSource;
    is_final: true;
  }
>;

export type ErrorEvent = RealtimeEventBase<
  "error",
  {
    code: string;
    message: string;
    details?: Record<string, unknown> | null;
  }
>;

export interface SttStartEvent {
  type: "stt.start";
  session_id: string;
  conversation_id: string;
  turn_id: string;
  language: "zh-CN";
  audio_format: AudioFormat;
}

export interface AudioFormat {
  encoding: "pcm_s16le";
  sample_rate: 16000;
  channels: 1;
}

export interface SttStopEvent {
  type: "stt.stop";
  session_id: string;
  turn_id: string;
}

export interface SttTranscriptPartial {
  type: "transcript.partial";
  session_id: string;
  conversation_id: string;
  turn_id: string;
  text: string;
  is_final: false;
  timestamp: string;
}

export interface SttTranscriptFinal {
  type: "transcript.final";
  session_id: string;
  conversation_id: string;
  turn_id: string;
  text: string;
  is_final: true;
  confidence?: number | null;
  timestamp: string;
}

export interface STTRecognizeResponse {
  text: string;
  confidence: number | null;
  duration_ms: number | null;
  provider: string;
  language: string;
}

export interface ProviderConfigResponse {
  digital_human: DigitalHumanProviderConfig[];
  llm: LlmProviderConfig[];
  stt: SttProviderConfig[];
}

export interface DigitalHumanProviderConfig {
  provider: string;
  enabled: boolean;
  connection_modes: DigitalHumanConnectionMode[];
  default_avatar_id: string | null;
  default_voice_id: string | null;
  supports_transcript: boolean;
  supports_interrupt: boolean;
  supports_chinese: boolean;
}

export interface LlmProviderConfig {
  provider: string;
  enabled: boolean;
  default_model: string | null;
}

export interface SttProviderConfig {
  provider: SttMode;
  enabled: boolean;
}

export interface SaveProviderConfigRequest {
  provider_type: "digital_human" | "llm" | "stt";
  provider: string;
  api_key: string;
  base_url?: string | null;
  default_avatar_id?: string | null;
  default_voice_id?: string | null;
  enabled: boolean;
}

export interface SaveProviderConfigResponse {
  provider_type: "digital_human" | "llm" | "stt";
  provider: string;
  enabled: boolean;
  updated_at: string;
}

export interface ClientEventLogRequest {
  session_id?: string | null;
  conversation_id?: string | null;
  event_type: string;
  event_name: string;
  payload?: Record<string, unknown> | null;
  occurred_at: string;
}

export interface ClientEventLogResponse {
  logged: true;
}

export interface HealthResponse {
  status: "ok";
  service: "realtime-avatar-backend";
  version: string;
  time: string;
}
