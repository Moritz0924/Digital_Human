<template>
  <section class="sidebar-section ask-section">
    <h3><span></span>自由提问</h3>
    <div class="ask-box">
      <textarea v-model="question" :placeholder="placeholderText" :disabled="disabled" @keydown.enter.prevent="submit"></textarea>
      <button class="send-mini" :disabled="disabled" @click="submit">➤</button>
    </div>

    <section class="voice-section">
      <h3><span></span>语音提问</h3>
      <button class="voice-button" :class="`voice-${voiceState}`" :disabled="voiceDisabled" @click="$emit('voice')">
        <span>{{ voiceIcon }}</span>
      </button>
      <p>{{ voiceText }}</p>
    </section>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'

type VoiceState = 'idle' | 'recording' | 'recognizing' | 'success' | 'error'

const props = withDefaults(
  defineProps<{
    disabled?: boolean
    sessionReady?: boolean
    modelValue?: string
    voiceState?: VoiceState
  }>(),
  {
    modelValue: '',
    voiceState: 'idle'
  }
)

const emit = defineEmits<{
  ask: [question: string]
  voice: []
  'update:modelValue': [value: string]
}>()

const question = computed({
  get: () => props.modelValue,
  set: (value: string) => emit('update:modelValue', value)
})

const placeholderText = computed(() => (props.sessionReady ? '请输入您的问题...' : '提问时将自动创建后端数字人会话...'))
const voiceDisabled = computed(() => props.disabled || props.voiceState === 'recognizing')

const voiceIcon = computed(() => {
  if (props.voiceState === 'recording') return '■'
  if (props.voiceState === 'recognizing') return '…'
  if (props.voiceState === 'success') return '✓'
  if (props.voiceState === 'error') return '!'
  return '🎙'
})

const voiceText = computed(() => {
  if (props.voiceState === 'recording') return '正在聆听，再次点击停止'
  if (props.voiceState === 'recognizing') return '正在识别语音...'
  if (props.voiceState === 'success') return '识别文本已回填，可确认后发送'
  if (props.voiceState === 'error') return '识别失败，请重试或直接输入'
  return props.sessionReady ? '点击开始说话' : '未创建会话时会自动创建数字人会话'
})

function submit() {
  if (props.disabled) return
  const value = question.value.trim()
  if (!value) return
  emit('ask', value)
  emit('update:modelValue', '')
}
</script>
