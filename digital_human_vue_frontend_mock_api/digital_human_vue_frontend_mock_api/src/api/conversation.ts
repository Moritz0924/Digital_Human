import { apiRequest } from './http'
import type { ConversationDetail, SaveMessageRequest, SaveMessageResponse } from '../types/api'

export function saveMessage(conversationId: string, payload: SaveMessageRequest): Promise<SaveMessageResponse> {
  return apiRequest<SaveMessageResponse>(`/conversations/${encodeURIComponent(conversationId)}/messages`, {
    method: 'POST',
    body: payload
  })
}

export function getConversation(conversationId: string, limit = 50, before?: string): Promise<ConversationDetail> {
  const params = new URLSearchParams({ limit: String(limit) })
  if (before) params.set('before', before)
  return apiRequest<ConversationDetail>(`/conversations/${encodeURIComponent(conversationId)}?${params.toString()}`)
}
