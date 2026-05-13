import { ApiRequestError } from '../api/http'
import type { DigitalHumanConnection } from '../types/api'
import type { AppStatus } from '../types/demo'

export interface DigitalHumanClientHandle {
  mode: DigitalHumanConnection['mode']
  disconnect: () => Promise<void>
}

export interface DigitalHumanClientOptions {
  onStatusChange?: (status: Extract<AppStatus, 'connecting' | 'connected' | 'listening'>) => void
}

function wait(ms: number) {
  return new Promise((resolve) => window.setTimeout(resolve, ms))
}

function connectionError(message: string, details?: Record<string, unknown>) {
  return new ApiRequestError({
    code: 'PROVIDER_CONNECTION_FAILED',
    message,
    details
  })
}

function assertConnectionPayload(connection: DigitalHumanConnection) {
  if (connection.mode === 'iframe' && !connection.iframe?.url) {
    throw connectionError('数字人 iframe 连接缺少 URL。', { mode: connection.mode })
  }
  if (connection.mode === 'sdk' && !connection.sdk?.vendor) {
    throw connectionError('数字人 SDK 连接缺少 vendor 参数。', { mode: connection.mode })
  }
  if (connection.mode === 'webrtc' && !connection.webrtc?.signaling_url) {
    throw connectionError('数字人 WebRTC 连接缺少 signaling_url。', { mode: connection.mode })
  }
}

export async function connectDigitalHuman(
  connection: DigitalHumanConnection,
  options: DigitalHumanClientOptions = {}
): Promise<DigitalHumanClientHandle> {
  assertConnectionPayload(connection)
  options.onStatusChange?.('connecting')

  // MVP keeps the real provider SDK behind this client boundary. The mock/iframe path
  // becomes connected once the stage has a valid provider connection payload to render.
  await wait(connection.mode === 'iframe' ? 180 : 260)
  options.onStatusChange?.('connected')

  await wait(120)
  options.onStatusChange?.('listening')

  return {
    mode: connection.mode,
    async disconnect() {
      options.onStatusChange?.('connected')
      await wait(50)
    }
  }
}
