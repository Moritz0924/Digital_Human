# 即梦数字人 Vue 前端

这是数字人 MVP 的 Vue 3 + Vite + TypeScript 前端。

## 当前能力

- 通过 `POST /api/v1/realtime/sessions` 创建后端会话。
- 保留 Mock 模式用于本地开发。
- 支持即梦模式：渲染数字人源图，通过后端 `speak` 接口提交视频生成任务，轮询驱动状态，并播放返回的视频 URL。
- 录制浏览器端短音频，并通过 `POST /api/v1/stt/recognize` 发送到后端 STT。
- 通过后端对话 API 保存用户和助手消息。
- 通过 `DELETE /api/v1/realtime/sessions/{session_id}` 关闭会话。

## 本地启动

```bash
npm install
cp .env.example .env
npm run dev
```

默认前端地址：

```text
http://localhost:5173
```

## 后端依赖

请先启动 FastAPI 后端：

```text
http://localhost:8000/api/v1
```

本地开发时，Vite 会把 `/api` 代理到 `http://127.0.0.1:8000`。

## 环境变量

```env
VITE_API_BASE_URL=/api/v1
VITE_DEFAULT_PROVIDER=mock
VITE_DEFAULT_AVATAR_ID=mock_avatar
VITE_DEFAULT_VOICE_ID=mock_voice
VITE_JIMENG_AVATAR_IMAGE_URL=
VITE_JIMENG_AUDIO_URL=
VITE_JIMENG_POLL_INTERVAL_SECONDS=3
VITE_JIMENG_POLL_ATTEMPTS=20
VITE_DEFAULT_LLM_PROVIDER=provider_builtin
VITE_DEFAULT_STT_MODE=backend
VITE_DEFAULT_LANGUAGE=zh-CN
VITE_STT_MODE=server
VITE_MAX_RECORD_SECONDS=5
```

真实即梦模式下，请设置 `VITE_DEFAULT_PROVIDER=jimeng`，并提供一个 HTTP(S) 数字人头像图片 URL。即梦 AK/SK 只能保存在后端 `.env` 中。

## 构建

```bash
npm run build
```
