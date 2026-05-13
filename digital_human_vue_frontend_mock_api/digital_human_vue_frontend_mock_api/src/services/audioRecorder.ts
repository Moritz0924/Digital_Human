export class AudioRecorderError extends Error {
  code: 'UNSUPPORTED' | 'PERMISSION_DENIED' | 'NO_AUDIO'

  constructor(code: AudioRecorderError['code'], message: string) {
    super(message)
    this.name = 'AudioRecorderError'
    this.code = code
  }
}

export class AudioRecorder {
  private mediaRecorder: MediaRecorder | null = null
  private stream: MediaStream | null = null
  private chunks: Blob[] = []

  get recording() {
    return this.mediaRecorder?.state === 'recording'
  }

  async start() {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      throw new AudioRecorderError('UNSUPPORTED', '当前浏览器不支持录音，请使用 Chrome 或 Edge 桌面版。')
    }

    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    } catch (error) {
      throw new AudioRecorderError(
        'PERMISSION_DENIED',
        error instanceof Error ? error.message : '无法访问麦克风，请检查浏览器权限。'
      )
    }

    this.chunks = []
    const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus') ? 'audio/webm;codecs=opus' : 'audio/webm'
    this.mediaRecorder = new MediaRecorder(this.stream, { mimeType })
    this.mediaRecorder.addEventListener('dataavailable', (event) => {
      if (event.data.size > 0) this.chunks.push(event.data)
    })
    this.mediaRecorder.start()
  }

  async stop(): Promise<Blob> {
    if (!this.mediaRecorder || this.mediaRecorder.state === 'inactive') {
      throw new AudioRecorderError('NO_AUDIO', '当前没有正在录制的音频。')
    }

    const recorder = this.mediaRecorder
    await new Promise<void>((resolve) => {
      recorder.addEventListener('stop', () => resolve(), { once: true })
      recorder.stop()
    })

    this.stream?.getTracks().forEach((track) => track.stop())
    this.stream = null
    this.mediaRecorder = null

    const blob = new Blob(this.chunks, { type: recorder.mimeType || 'audio/webm' })
    this.chunks = []
    if (!blob.size) {
      throw new AudioRecorderError('NO_AUDIO', '没有采集到有效音频。')
    }
    return blob
  }

  async cancel() {
    if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
      this.mediaRecorder.stop()
    }
    this.stream?.getTracks().forEach((track) => track.stop())
    this.stream = null
    this.mediaRecorder = null
    this.chunks = []
  }
}
