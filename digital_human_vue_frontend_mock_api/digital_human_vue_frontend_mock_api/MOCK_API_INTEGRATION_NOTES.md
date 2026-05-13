# Mock API 集成说明

## 变更内容

在现有 Vue 界面中加入了后端 Mock API 集成。

### 新增文件

```text
src/types/api.ts
src/types/session.ts
src/api/http.ts
src/api/realtime.ts
src/api/conversation.ts
.env.example
```

### 修改文件

```text
src/types/demo.ts
src/components/DashboardView.vue
src/components/DigitalHumanStage.vue
src/components/FreeAskBox.vue
src/styles.css
README.md
```

## 主流程

```text
开始会话
  -> POST /api/v1/realtime/sessions
  -> 保存 session_id / conversation_id / connection
  -> 渲染 Mock iframe 连接

提问
  -> POST /api/v1/conversations/{conversation_id}/messages as user
  -> 生成本地演示回答
  -> POST /api/v1/conversations/{conversation_id}/messages as assistant
  -> 更新本地历史记录并播放浏览器 TTS

关闭会话
  -> DELETE /api/v1/realtime/sessions/{session_id}
```

## 验证

`npm run build` 已通过。

## 暂未包含

```text
真实数字人 SDK
真实 WebRTC 流
后端 STT WebSocket
Pinia 状态仓库
路由级页面
真实供应商 transcript
```
