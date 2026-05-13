<template>
  <div class="dashboard-grid">
    <aside class="side-tools">
      <button class="tool-btn active" title="形象设置">
        <span>◌</span>
        <small>形象设置</small>
      </button>
      <button class="tool-btn" title="声音设置">
        <span>◖</span>
        <small>声音设置</small>
      </button>
    </aside>

    <section class="left-column">
      <DigitalHumanStage
        :status="status"
        :connection="connection"
        :video-url="generatedVideoUrl"
        :drive-id="activeDriveId"
        :drive-status="activeDriveStatus"
      />
      <HistoryPanel :items="history" @toggle-item="toggleHistoryItem" />
    </section>

    <section class="answer-panel panel-card">
      <div class="section-title">
        <span class="title-accent"></span>
        <h2>数字人回答</h2>
      </div>
      <article class="answer-content">
        <template v-if="status === 'creating' || status === 'connecting'">
          <p class="muted">正在创建并连接数字人会话，请稍候……</p>
        </template>
        <template v-else-if="status === 'thinking'">
          <p class="muted">数字人正在整理答案，请稍候……</p>
        </template>
        <template v-else-if="errorMessage">
          <p class="error-text">{{ errorMessage }}</p>
        </template>
        <template v-else>
          <p>{{ activeAnswer }}</p>
        </template>
      </article>
      <footer class="answer-actions">
        <button @click="copyAnswer">⧉ 复制</button>
        <button>♡ 点赞</button>
        <button>○ 不满意</button>
        <time>{{ activeTime }}</time>
      </footer>
    </section>

    <aside class="right-sidebar panel-card">
      <section class="session-widget">
        <div>
          <strong>后端会话</strong>
          <span :class="['session-badge', `session-${status}`]">{{ statusText }}</span>
        </div>
        <p v-if="sessionId">Session：{{ shortId(sessionId) }}</p>
        <p v-else>当前未创建会话</p>
        <p v-if="conversationId">Conversation：{{ shortId(conversationId) }}</p>
        <p v-if="connection">Connection：{{ connection.mode }}</p>
        <p v-if="lastRequestId" class="request-id">Request：{{ lastRequestId }}</p>
        <div class="session-actions">
          <button :disabled="isStarting || Boolean(sessionId)" @click="startSession">开始会话</button>
          <button :disabled="!sessionId || isBusy" @click="closeSession">结束会话</button>
        </div>
      </section>

      <SceneSelector v-model="scene" />
      <QuestionList :questions="questions" @select="handleQuestion" />
      <FreeAskBox
        :model-value="draftQuestion"
        :disabled="questionDisabled"
        :session-ready="Boolean(sessionId)"
        :voice-state="voiceState"
        @update:model-value="handleDraftQuestionUpdate"
        @ask="handleFreeAsk"
        @voice="handleVoiceAsk"
      />
    </aside>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import DigitalHumanStage from './DigitalHumanStage.vue'
import HistoryPanel from './HistoryPanel.vue'
import SceneSelector from './SceneSelector.vue'
import QuestionList from './QuestionList.vue'
import FreeAskBox from './FreeAskBox.vue'
import { saveMessage } from '../api/conversation'
import {
  closeRealtimeSession,
  createRealtimeSession,
  getRealtimeDriveStatus,
  getRealtimeSession,
  speakRealtimeSession
} from '../api/realtime'
import { recognizeAudio } from '../api/stt'
import { demoQuestions } from '../data/demoQuestions'
import { AudioRecorder } from '../services/audioRecorder'
import { connectDigitalHuman, type DigitalHumanClientHandle } from '../services/digitalHumanClient'
import { getDemoAnswer } from '../services/demoAnswerService'
import { speakText as speakTextWithBrowser, stopSpeak } from '../services/speechSynthesisService'
import type { DigitalHumanConnection, MessageSource, RealtimeSessionDetail, SaveMessageRequest } from '../types/api'
import type { AppStatus, HistoryItem, SceneKey } from '../types/demo'
import { ApiRequestError } from '../api/http'

const scene = ref<SceneKey>('enterprise')
const status = ref<AppStatus>('idle')
const questions = demoQuestions
const activeAnswer = ref(
  '请选择一个问题，或输入你想了解的科普内容。数字人会在这里展示完整答案，并通过语音进行讲解。'
)
const activeTime = ref(currentDateTime())
const errorMessage = ref<string | null>(null)
const lastRequestId = ref<string | null>(null)
const draftQuestion = ref('')
const draftQuestionSource = ref<MessageSource>('manual_input')
const voiceState = ref<'idle' | 'recording' | 'recognizing' | 'success' | 'error'>('idle')

const sessionId = ref<string | null>(null)
const conversationId = ref<string | null>(null)
const connection = ref<DigitalHumanConnection | null>(null)
const activeDriveId = ref<string | null>(null)
const activeDriveStatus = ref<string | null>(null)
const generatedVideoUrl = ref<string | null>(null)
const digitalHumanHandle = ref<DigitalHumanClientHandle | null>(null)
const audioRecorder = ref<AudioRecorder | null>(null)
const voiceStopTimer = ref<number | null>(null)

const history = ref<HistoryItem[]>([
  {
    id: 'h1',
    question: '数字人技术的核心组成部分有哪些？',
    answer:
      '数字人技术的核心组成部分包括人物建模与渲染、动作与表情驱动、语音与语言交互、知识与逻辑驱动等能力。',
    time: '2024-05-20 14:32',
    expanded: false
  },
  {
    id: 'h2',
    question: '如何将数字人应用于企业服务？',
    answer:
      '数字人可应用于智能客服、业务咨询、产品演示、员工培训等场景，7x24 小时在线服务，提升响应效率与用户体验，降低运营成本。',
    time: '2024-05-20 10:18',
    expanded: true
  },
  {
    id: 'h3',
    question: '数字人和虚拟主播有什么区别？',
    answer:
      '数字人更侧重交互与服务，具备智能对话与业务处理能力；虚拟主播更侧重内容输出与直播表现。',
    time: '2024-05-19 16:45',
    expanded: false
  }
])

const isStarting = computed(() => status.value === 'creating' || status.value === 'connecting')
const isBusy = computed(() => isStarting.value || status.value === 'thinking' || status.value === 'speaking')
const questionDisabled = computed(() => isBusy.value)

const statusText = computed(() => {
  const map: Record<AppStatus, string> = {
    idle: '未开始',
    creating: '创建中',
    connecting: '连接中',
    connected: '已连接',
    listening: '聆听中',
    transcribing: '识别中',
    thinking: '思考中',
    speaking: '讲解中',
    interrupted: '已打断',
    closed: '已结束',
    failed: '异常'
  }
  return map[status.value]
})

function currentDateTime() {
  const now = new Date()
  const pad = (num: number) => String(num).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(
    now.getMinutes()
  )}`
}

function makeId(prefix: string) {
  const random = typeof crypto !== 'undefined' && 'randomUUID' in crypto ? crypto.randomUUID() : String(Date.now())
  return `${prefix}_${random}`
}

function wait(ms: number) {
  return new Promise((resolve) => window.setTimeout(resolve, ms))
}

function isJimengConnection(value: DigitalHumanConnection | null | undefined) {
  return value?.mode === 'sdk' && value.sdk?.vendor === 'jimeng'
}

async function syncProviderStatus(currentSessionId: string, attempts = 4): Promise<RealtimeSessionDetail | null> {
  for (let index = 0; index < attempts; index += 1) {
    const detail = await getRealtimeSession(currentSessionId, { syncProvider: true })
    status.value = detail.status === 'connected' ? 'connected' : detail.status
    if (detail.status === 'connected' || detail.status === 'failed' || detail.status === 'closed') return detail
    await wait(800)
  }
  return null
}

async function pollJimengDrive(currentSessionId: string, driveId: string) {
  const payload = connection.value?.sdk?.init_payload || {}
  const intervalSeconds = Number(payload.poll_interval_seconds || import.meta.env.VITE_JIMENG_POLL_INTERVAL_SECONDS || 3)
  const attempts = Number(payload.poll_attempts || import.meta.env.VITE_JIMENG_POLL_ATTEMPTS || 20)
  activeDriveStatus.value = 'submitted'

  for (let index = 0; index < Math.max(1, attempts); index += 1) {
    await wait(Math.max(1, intervalSeconds) * 1000)
    const detail = await getRealtimeDriveStatus(currentSessionId, driveId)
    activeDriveStatus.value = detail.status
    if (detail.video_url) {
      generatedVideoUrl.value = detail.video_url
      activeAnswer.value = '即梦数字人视频已生成，可在左侧舞台预览播放。'
      status.value = 'listening'
      return detail
    }
    if (detail.status === 'failed') {
      throw new Error(detail.fail_reason || '即梦数字人视频生成失败。')
    }
  }

  throw new Error('即梦数字人视频仍在生成中，请稍后重新查询任务状态。')
}

function shortId(value: string) {
  if (value.length <= 12) return value
  return `${value.slice(0, 8)}…${value.slice(-4)}`
}

function formatError(error: unknown) {
  if (error instanceof ApiRequestError) {
    lastRequestId.value = error.requestId ?? null
    return `${error.message}${error.requestId ? `（错误编号：${error.requestId}）` : ''}`
  }
  if (error instanceof Error) return error.message
  return '发生未知错误。'
}

function clearVoiceStopTimer() {
  if (voiceStopTimer.value !== null) {
    window.clearTimeout(voiceStopTimer.value)
    voiceStopTimer.value = null
  }
}

async function startSession() {
  if (sessionId.value || isStarting.value) return
  stopSpeak()
  errorMessage.value = null
  activeDriveId.value = null
  activeDriveStatus.value = null
  generatedVideoUrl.value = null
  status.value = 'creating'
  activeAnswer.value = '正在请求后端创建数字人会话……'
  let createdSessionId: string | null = null

  try {
    const session = await createRealtimeSession({
      provider: import.meta.env.VITE_DEFAULT_PROVIDER || 'mock',
      avatar_id: import.meta.env.VITE_DEFAULT_AVATAR_ID || 'mock_avatar',
      voice_id: import.meta.env.VITE_DEFAULT_VOICE_ID || 'mock_voice',
      conversation_id: null,
      metadata: {
        client: 'web',
        page: 'dashboard',
        scene: scene.value,
        image_url: import.meta.env.VITE_JIMENG_AVATAR_IMAGE_URL || undefined
      }
    })
    createdSessionId = session.session_id

    sessionId.value = session.session_id
    conversationId.value = session.conversation_id
    connection.value = session.connection
    activeAnswer.value = `后端会话已创建，正在通过 ${session.connection.mode} 模式连接数字人。`

    if (isJimengConnection(session.connection)) {
      activeAnswer.value = '即梦主体识别任务已提交，正在同步任务状态。'
      const synced = await syncProviderStatus(session.session_id)
      if (synced?.status === 'failed') {
        throw new Error(synced.fail_reason || '即梦主体识别任务失败。')
      }
    }

    digitalHumanHandle.value = await connectDigitalHuman(session.connection, {
      onStatusChange(nextStatus) {
        status.value = nextStatus
      }
    })
    activeAnswer.value = `数字人已连接，当前连接模式：${session.connection.mode}。你现在可以提问。`
  } catch (error) {
    if (createdSessionId) {
      await closeRealtimeSession(createdSessionId).catch(() => undefined)
    }
    sessionId.value = null
    conversationId.value = null
    connection.value = null
    activeDriveId.value = null
    activeDriveStatus.value = null
    generatedVideoUrl.value = null
    digitalHumanHandle.value = null
    status.value = 'failed'
    errorMessage.value = formatError(error)
    activeAnswer.value = '数字人会话创建或连接失败，请检查后端服务和 Provider 配置。'
  }
}

async function closeSession() {
  if (!sessionId.value) return
  stopSpeak()
  clearVoiceStopTimer()
  await audioRecorder.value?.cancel()
  audioRecorder.value = null
  voiceState.value = 'idle'
  const closingSessionId = sessionId.value
  try {
    await digitalHumanHandle.value?.disconnect()
    await closeRealtimeSession(closingSessionId)
    status.value = 'closed'
    activeAnswer.value = '会话已结束。需要继续演示时，可以重新点击“开始会话”。'
  } catch (error) {
    status.value = 'failed'
    errorMessage.value = formatError(error)
  } finally {
    sessionId.value = null
    conversationId.value = null
    connection.value = null
    activeDriveId.value = null
    activeDriveStatus.value = null
    generatedVideoUrl.value = null
    digitalHumanHandle.value = null
  }
}

async function ensureSession() {
  if (sessionId.value && conversationId.value) return true
  await startSession()
  return Boolean(sessionId.value && conversationId.value)
}

async function persistMessage(payload: SaveMessageRequest) {
  if (!conversationId.value) throw new Error('Conversation is not ready.')
  return saveMessage(conversationId.value, payload)
}

function handleDraftQuestionUpdate(value: string) {
  draftQuestion.value = value
  draftQuestionSource.value = 'manual_input'
}

function handleFreeAsk(question: string) {
  void handleQuestion(question, draftQuestionSource.value)
}

async function handleQuestion(question: string, source: MessageSource = 'manual_input') {
  const trimmed = question.trim()
  if (!trimmed || questionDisabled.value) return

  stopSpeak()
  clearVoiceStopTimer()
  if (audioRecorder.value?.recording) {
    await audioRecorder.value.cancel()
    audioRecorder.value = null
  }
  voiceState.value = 'idle'
  errorMessage.value = null
  status.value = 'thinking'
  activeAnswer.value = '数字人正在整理答案，请稍候……'

  try {
    const ready = await ensureSession()
    if (!ready || !sessionId.value) throw new Error('后端会话尚未创建。')

    status.value = 'thinking'
    const turnId = makeId('turn')
    const now = currentDateTime()

    await persistMessage({
      session_id: sessionId.value,
      turn_id: turnId,
      role: 'user',
      content: trimmed,
      source,
      is_final: true,
      provider_event_id: null,
      started_at: null,
      ended_at: null,
      metadata: {
        scene: scene.value,
        mode: source === 'backend_stt' ? 'backend_stt_reviewed_input' : 'frontend_manual_input'
      }
    })

    const answer = getDemoAnswer(trimmed)
    activeAnswer.value = answer
    activeTime.value = now

    await persistMessage({
      session_id: sessionId.value,
      turn_id: turnId,
      role: 'assistant',
      content: answer,
      source: 'digital_human',
      is_final: true,
      provider_event_id: null,
      started_at: null,
      ended_at: null,
      metadata: {
        scene: scene.value,
        mode: 'demo_answer_service'
      }
    })

    history.value.unshift({
      id: makeId('history'),
      turnId,
      question: trimmed,
      answer,
      time: activeTime.value,
      expanded: true
    })
    history.value = history.value.slice(0, 5)

    draftQuestionSource.value = 'manual_input'
    status.value = 'speaking'
    generatedVideoUrl.value = null
    activeDriveId.value = null
    activeDriveStatus.value = null
    if (isJimengConnection(connection.value)) {
      activeAnswer.value = '即梦视频生成任务已提交，正在等待结果返回……'
      const drive = await speakRealtimeSession(sessionId.value, {
        text: answer,
        interrupt: true,
        voice_id: import.meta.env.VITE_JIMENG_AUDIO_URL || import.meta.env.VITE_DEFAULT_VOICE_ID || null
      })
      activeDriveId.value = drive.drive_id
      activeDriveStatus.value = String(drive.provider_payload?.status || drive.provider_payload?.task_status || 'submitted')
      const immediateVideoUrl = String(drive.provider_payload?.video_url || '')
      if (immediateVideoUrl) {
        generatedVideoUrl.value = immediateVideoUrl
        status.value = 'listening'
        activeAnswer.value = '即梦数字人视频已生成，可在左侧舞台预览播放。'
      } else {
        await pollJimengDrive(sessionId.value, drive.drive_id)
      }
    } else {
      speakTextWithBrowser(answer, () => {
        if (status.value === 'speaking') status.value = sessionId.value ? 'listening' : 'idle'
      })
    }
  } catch (error) {
    status.value = 'failed'
    errorMessage.value = formatError(error)
    activeAnswer.value = '本轮提问处理失败，请检查后端 API 或数字人会话状态。'
  }
}

async function stopVoiceRecordingAndRecognize() {
  if (!audioRecorder.value) return
  clearVoiceStopTimer()
  voiceState.value = 'recognizing'
  status.value = 'transcribing'
  activeAnswer.value = '录音已结束，正在提交后端 STT 识别……'

  try {
    const audio = await audioRecorder.value.stop()
    audioRecorder.value = null
    const result = await recognizeAudio(audio, import.meta.env.VITE_DEFAULT_LANGUAGE || 'zh-CN')
    draftQuestion.value = result.text
    draftQuestionSource.value = 'backend_stt'
    voiceState.value = 'success'
    status.value = sessionId.value ? 'listening' : 'idle'
    activeAnswer.value = `识别完成：${result.text}`
  } catch (error) {
    audioRecorder.value = null
    voiceState.value = 'error'
    status.value = sessionId.value ? 'listening' : 'idle'
    errorMessage.value = formatError(error)
    activeAnswer.value = '语音识别失败，可以重试或直接输入问题。'
  }
}

async function handleVoiceAsk() {
  if (questionDisabled.value || voiceState.value === 'recognizing') return

  if (voiceState.value === 'recording') {
    await stopVoiceRecordingAndRecognize()
    return
  }

  stopSpeak()
  errorMessage.value = null
  voiceState.value = 'recording'
  status.value = 'transcribing'
  activeAnswer.value = '正在录音，请对数字人说出问题。再次点击可提前停止。'

  try {
    const ready = await ensureSession()
    if (!ready) throw new Error('后端会话尚未创建。')

    audioRecorder.value = new AudioRecorder()
    await audioRecorder.value.start()
    const maxSeconds = Number(import.meta.env.VITE_MAX_RECORD_SECONDS || 5)
    voiceStopTimer.value = window.setTimeout(() => {
      void stopVoiceRecordingAndRecognize()
    }, Math.max(1, maxSeconds) * 1000)
  } catch (error) {
    clearVoiceStopTimer()
    await audioRecorder.value?.cancel()
    audioRecorder.value = null
    voiceState.value = 'error'
    status.value = sessionId.value ? 'listening' : 'idle'
    errorMessage.value = formatError(error)
    activeAnswer.value = '无法开始语音提问，请检查麦克风权限或后端会话状态。'
  }
}

function toggleHistoryItem(id: string) {
  history.value = history.value.map((item) => (item.id === id ? { ...item, expanded: !item.expanded } : item))
}

async function copyAnswer() {
  try {
    await navigator.clipboard.writeText(activeAnswer.value)
  } catch {
    // Clipboard API may be unavailable in non-secure contexts. Ignore for MVP.
  }
}
</script>
