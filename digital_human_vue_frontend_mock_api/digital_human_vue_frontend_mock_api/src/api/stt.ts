import { ApiRequestError, apiUrl } from './http'
import type { ApiResponse, STTRecognizeResponse } from '../types/api'

export async function recognizeAudio(audio: Blob, language = 'zh-CN'): Promise<STTRecognizeResponse> {
  const form = new FormData()
  const extension = audio.type.includes('wav') ? 'wav' : 'webm'
  form.set('file', audio, `voice-question.${extension}`)
  form.set('language', language)

  let response: Response
  try {
    response = await fetch(apiUrl('/stt/recognize'), {
      method: 'POST',
      headers: {
        Accept: 'application/json'
      },
      body: form
    })
  } catch (error) {
    throw new ApiRequestError(
      {
        code: 'NETWORK_ERROR',
        message: error instanceof Error ? error.message : 'Network request failed.'
      },
      undefined,
      undefined
    )
  }

  let payload: ApiResponse<STTRecognizeResponse>
  try {
    payload = (await response.json()) as ApiResponse<STTRecognizeResponse>
  } catch {
    throw new ApiRequestError(
      {
        code: 'INVALID_JSON_RESPONSE',
        message: 'Backend returned a non-JSON STT response.',
        details: { status: response.status }
      },
      undefined,
      response.status
    )
  }

  if (!payload.success) {
    throw new ApiRequestError(payload.error, payload.request_id, response.status)
  }

  return payload.data
}
