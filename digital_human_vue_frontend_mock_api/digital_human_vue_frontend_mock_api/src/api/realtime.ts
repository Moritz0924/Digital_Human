import { apiRequest } from './http'
import type {
  CloseRealtimeSessionResponse,
  CreateRealtimeSessionRequest,
  CreateRealtimeSessionResponse,
  RealtimeDriveStatusResponse,
  RealtimeSessionDetail,
  SpeakTextRequest,
  SpeakTextResponse,
  SttMode
} from '../types/api'

function envValue(key: string, fallback: string) {
  return String(import.meta.env[key] || fallback)
}

export function buildDefaultRealtimeSessionRequest(
  overrides: Partial<CreateRealtimeSessionRequest> = {}
): CreateRealtimeSessionRequest {
  return {
    provider: envValue('VITE_DEFAULT_PROVIDER', 'mock'),
    avatar_id: envValue('VITE_DEFAULT_AVATAR_ID', 'mock_avatar'),
    voice_id: envValue('VITE_DEFAULT_VOICE_ID', 'mock_voice'),
    language: 'zh-CN',
    llm_provider: envValue('VITE_DEFAULT_LLM_PROVIDER', 'provider_builtin'),
    stt_mode: envValue('VITE_DEFAULT_STT_MODE', 'backend') as SttMode,
    conversation_id: null,
    metadata: {
      client: 'web',
      page: 'dashboard'
    },
    ...overrides
  }
}

export function createRealtimeSession(
  payload: Partial<CreateRealtimeSessionRequest> = {}
): Promise<CreateRealtimeSessionResponse> {
  return apiRequest<CreateRealtimeSessionResponse>('/realtime/sessions', {
    method: 'POST',
    body: buildDefaultRealtimeSessionRequest(payload)
  })
}

export function getRealtimeSession(
  sessionId: string,
  options: { syncProvider?: boolean } = {}
): Promise<RealtimeSessionDetail> {
  const query = options.syncProvider ? '?sync_provider=true' : ''
  return apiRequest<RealtimeSessionDetail>(`/realtime/sessions/${encodeURIComponent(sessionId)}${query}`)
}

export function closeRealtimeSession(sessionId: string): Promise<CloseRealtimeSessionResponse> {
  return apiRequest<CloseRealtimeSessionResponse>(`/realtime/sessions/${encodeURIComponent(sessionId)}`, {
    method: 'DELETE'
  })
}

export function speakRealtimeSession(sessionId: string, payload: SpeakTextRequest): Promise<SpeakTextResponse> {
  return apiRequest<SpeakTextResponse>(`/realtime/sessions/${encodeURIComponent(sessionId)}/speak`, {
    method: 'POST',
    body: payload
  })
}

export function getRealtimeDriveStatus(
  sessionId: string,
  driveId: string
): Promise<RealtimeDriveStatusResponse> {
  return apiRequest<RealtimeDriveStatusResponse>(
    `/realtime/sessions/${encodeURIComponent(sessionId)}/drives/${encodeURIComponent(driveId)}`
  )
}
