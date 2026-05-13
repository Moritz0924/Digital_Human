<template>
  <main class="app-shell">
    <header class="window-header">
      <section class="brand-area">
        <div class="app-mark">元</div>
        <div>
          <h1>元启 · 即梦数字人助手</h1>
          <p>面向讲座演示的即梦 AI 数字人视频生成系统</p>
        </div>
      </section>

      <section class="window-actions" aria-label="窗口操作">
        <button class="icon-btn">☰</button>
        <button class="icon-btn">—</button>
        <button class="icon-btn">□</button>
        <button class="icon-btn">×</button>
      </section>
    </header>

    <DashboardView />
  </main>
</template>

<script setup lang="ts">
import DashboardView from './components/DashboardView.vue'
</script>
