<template>
  <section class="human-stage panel-card" :class="`stage-${status}`">
    <div class="stage-media">
      <template v-if="isJimengSdk">
        <video
          v-if="videoUrl"
          class="avatar-video"
          :src="videoUrl"
          autoplay
          controls
          playsinline
        ></video>
        <img v-else-if="jimengImageUrl" class="avatar-image" :src="jimengImageUrl" alt="Jimeng avatar source" />
        <div class="provider-placeholder" :class="{ compact: Boolean(videoUrl) }">
          <strong>{{ videoUrl ? '即梦视频已生成' : '即梦数字人生成中' }}</strong>
          <span>{{ jimengStatusText }}</span>
          <small v-if="jimengRoleTaskId">Role task: {{ jimengRoleTaskId }}</small>
          <small v-if="driveId">Video task: {{ driveId }}</small>
        </div>
      </template>

      <template v-else-if="connection?.mode === 'iframe' && iframeUrl">
        <iframe class="avatar-iframe" :src="iframeUrl" title="数字人 Iframe" />
        <div v-if="isMockIframe" class="mock-iframe-overlay">
          <strong>Mock Digital Human</strong>
          <span>后端 Mock 会话已连接</span>
          <small>{{ iframeUrl }}</small>
        </div>
      </template>

      <template v-else-if="connection?.mode === 'sdk'">
        <div class="provider-placeholder">
          <strong>{{ sdkTitle }}</strong>
          <span>当前 SDK vendor 暂未接入播放器。</span>
        </div>
      </template>

      <template v-else-if="connection?.mode === 'webrtc'">
        <div class="provider-placeholder">
          <strong>WebRTC 模式待接入</strong>
          <span>当前 connection 已返回 WebRTC 参数，后续可挂载远端 MediaStream。</span>
        </div>
      </template>

      <template v-else>
        <div class="booth-backdrop">
          <div class="brand-sign">
            <div class="sign-mark">Y</div>
            <div>
              <strong>元启科技</strong>
              <span>Yuanqi Technology</span>
              <em>智能驱动未来</em>
            </div>
          </div>
        </div>

        <div class="avatar-figure" aria-label="数字人展位">
          <div class="avatar-head">
            <div class="hair"></div>
            <div class="face">
              <i></i><i></i>
              <b></b>
            </div>
          </div>
          <div class="avatar-body">
            <div class="lapel left"></div>
            <div class="lapel right"></div>
            <div class="shirt"></div>
          </div>
          <div class="avatar-hands"></div>
        </div>
      </template>

      <div class="listen-strip">
        <span class="wave" v-for="n in 22" :key="n" :style="{ '--i': n }"></span>
        <strong>{{ statusText }}</strong>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { DigitalHumanConnection } from '../types/api'
import type { AppStatus } from '../types/demo'

const props = defineProps<{
  status: AppStatus
  connection?: DigitalHumanConnection | null
  videoUrl?: string | null
  driveId?: string | null
  driveStatus?: string | null
}>()

const iframeUrl = computed(() => props.connection?.iframe?.url || '')
const isMockIframe = computed(() => iframeUrl.value === 'about:blank')
const sdkPayload = computed(() => props.connection?.sdk?.init_payload || {})
const isJimengSdk = computed(() => props.connection?.mode === 'sdk' && props.connection.sdk?.vendor === 'jimeng')
const sdkTitle = computed(() => `SDK 参数已就绪：${props.connection?.sdk?.vendor || 'unknown'}`)
const jimengRoleTaskId = computed(() => String(sdkPayload.value.role_task_id || ''))
const jimengImageUrl = computed(() => String(sdkPayload.value.image_url || ''))
const videoUrl = computed(() => props.videoUrl || '')
const driveId = computed(() => props.driveId || '')

const jimengStatusText = computed(() => {
  if (videoUrl.value) return '生成结果已返回，可在舞台中预览播放。'
  if (props.driveStatus === 'processing') return '视频任务正在排队或生成，请稍候。'
  if (props.driveStatus === 'failed') return '视频任务生成失败，请检查后端返回的错误信息。'
  if (props.driveStatus === 'submitted') return '视频任务已提交，正在等待即梦返回结果。'
  return '已完成主体识别，提问后将提交即梦视频生成任务。'
})

const statusText = computed(() => {
  if (props.status === 'creating') return '正在创建会话...'
  if (props.status === 'connecting') return '正在连接数字人...'
  if (props.status === 'connected') return '数字人已连接'
  if (props.status === 'transcribing') return '正在识别语音...'
  if (props.status === 'thinking') return '正在思考...'
  if (props.status === 'speaking') return isJimengSdk.value ? '正在生成视频...' : '正在讲解...'
  if (props.status === 'interrupted') return '已打断回答'
  if (props.status === 'listening') return '正在聆听...'
  if (props.status === 'closed') return '会话已结束'
  if (props.status === 'failed') return '连接异常'
  return '数字人待机中'
})
</script>

