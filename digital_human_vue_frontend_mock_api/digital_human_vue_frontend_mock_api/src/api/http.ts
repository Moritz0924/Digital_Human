import type { ApiError, ApiResponse } from '../types/api'

const DEFAULT_API_BASE_URL = '/api/v1'

function getApiBaseUrl() {
  const value = import.meta.env.VITE_API_BASE_URL || DEFAULT_API_BASE_URL
  return String(value).replace(/\/+$/, '')
}

export class ApiRequestError extends Error {
  code: string
  requestId?: string
  details?: Record<string, unknown> | null
  status?: number

  constructor(error: ApiError, requestId?: string, status?: number) {
    super(error.message)
    this.name = 'ApiRequestError'
    this.code = error.code
    this.details = error.details
    this.requestId = requestId
    this.status = status
  }
}

export interface ApiRequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown
}

export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const url = `${getApiBaseUrl()}${path.startsWith('/') ? path : `/${path}`}`
  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')

  let body: BodyInit | undefined
  if (options.body !== undefined) {
    headers.set('Content-Type', 'application/json')
    body = JSON.stringify(options.body)
  }

  let response: Response
  try {
    response = await fetch(url, {
      ...options,
      headers,
      body
    })
  } catch (error) {
    throw new ApiRequestError(
      {
        code: 'NETWORK_ERROR',
        message: error instanceof Error ? error.message : 'Network request failed.',
        details: { url }
      },
      undefined,
      undefined
    )
  }

  let payload: ApiResponse<T> | null = null
  try {
    payload = (await response.json()) as ApiResponse<T>
  } catch {
    throw new ApiRequestError(
      {
        code: 'INVALID_JSON_RESPONSE',
        message: 'Backend returned a non-JSON response.',
        details: { url, status: response.status }
      },
      undefined,
      response.status
    )
  }

  if (!payload.success) {
    throw new ApiRequestError(payload.error, payload.request_id, response.status)
  }

  if (!response.ok) {
    throw new ApiRequestError(
      {
        code: 'HTTP_ERROR',
        message: `HTTP request failed with status ${response.status}.`,
        details: { url }
      },
      payload.request_id,
      response.status
    )
  }

  return payload.data
}

export function apiUrl(path: string): string {
  return `${getApiBaseUrl()}${path.startsWith('/') ? path : `/${path}`}`
}
