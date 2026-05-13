<template>
  <section class="history-panel panel-card" :class="{ collapsed: !expanded }">
    <button class="history-header" @click="expanded = !expanded">
      <span>◷ 历史记录</span>
      <b>{{ expanded ? '⌃' : '⌄' }}</b>
    </button>

    <div v-if="expanded" class="history-list">
      <article v-for="item in items" :key="item.id" class="history-item" :class="{ open: item.expanded }">
        <button class="history-row" @click="$emit('toggleItem', item.id)">
          <span class="history-question">{{ item.question }}</span>
          <time>{{ item.time }}</time>
          <b>{{ item.expanded ? '⌃' : '⌄' }}</b>
        </button>
        <div v-if="item.expanded" class="history-detail">
          <p><strong>问题：</strong>{{ item.question }}</p>
          <p><strong>回答：</strong>{{ item.answer }}</p>
        </div>
        <p v-else class="history-summary">{{ item.answer }}</p>
      </article>

      <button class="collapse-all" @click="expanded = false">收起历史记录 ⌃</button>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import type { HistoryItem } from '../types/demo'

defineProps<{ items: HistoryItem[] }>()
defineEmits<{ toggleItem: [id: string] }>()

const expanded = ref(true)
</script>
