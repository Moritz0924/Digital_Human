<template>
  <section class="sidebar-section">
    <h3><span></span>推荐问题</h3>
    <div class="question-stack">
      <button v-for="item in questions" :key="item.id" @click="$emit('select', item.text)">
        {{ item.text }}
        <b>›</b>
      </button>
    </div>
  </section>
</template>

<script setup lang="ts">
import type { DemoQuestion } from '../types/demo'

defineProps<{ questions: DemoQuestion[] }>()
defineEmits<{ select: [question: string] }>()
</script>
