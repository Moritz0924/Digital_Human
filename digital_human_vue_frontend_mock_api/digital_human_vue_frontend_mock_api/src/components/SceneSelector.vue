<template>
  <section class="sidebar-section">
    <h3><span></span>当前场景</h3>
    <div class="scene-select">
      <select :value="modelValue" @change="$emit('update:modelValue', ($event.target as HTMLSelectElement).value as any)">
        <option value="enterprise">企业知识问答</option>
        <option value="ai">AI 科普</option>
        <option value="space">宇宙科普</option>
        <option value="life">生命科学</option>
      </select>
      <span>⌄</span>
    </div>
  </section>
</template>

<script setup lang="ts">
import type { SceneKey } from '../types/demo'

defineProps<{ modelValue: SceneKey }>()
defineEmits<{ 'update:modelValue': [value: SceneKey] }>()
</script>
