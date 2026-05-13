# 实时语音对话数字人前后端接口契约 v1.0

## 0. 文档定位

本文档用于锁定实时语音对话数字人 MVP 的前后端接口。MVP 只围绕四个核心动作：创建实时数字人会话、前端接入数字人、保存用户语音转文字与数字人回复、结束实时会话。

前端不直接接触第三方数字人 API Key。所有真实密钥由后端保存，前端只接收临时连接信息。

---

## 1. 全局约定

### 1.1 Base URL

```http
/api/v1
```

### 1.2 请求格式

```http
Content-Type: application/json
```

### 1.3 时间格式

所有时间字段统一使用 ISO 8601 UTC 字符串。

```text
2026-05-08T12:30:00Z
```

### 1.4 ID 格式

内部 ID 使用 UUID 字符串。第三方供应商返回的 ID 使用独立字段：`provider_session_id`、`provider_event_id`。

---

## 2. 统一响应格式

### 2.1 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000000_xxx",
  "data": {}
}
```

### 2.2 失败响应

```json
{
  "success": false,
  "request_id": "req_1746700000000_xxx",
  "error": {
    "code": "PROVIDER_SESSION_CREATE_FAILED",
    "message": "创建数字人实时会话失败",
    "details": {
      "provider": "did",
      "reason": "invalid api key"
    }
  }
}
```

### 2.3 通用错误码

| 错误码 | 说明 |
|---|---|
| `VALIDATION_ERROR` | 请求参数错误 |
| `SESSION_NOT_FOUND` | 会话不存在 |
| `CONVERSATION_NOT_FOUND` | 对话不存在 |
| `PROVIDER_NOT_CONFIGURED` | 供应商未配置 |
| `PROVIDER_SESSION_CREATE_FAILED` | 创建第三方会话失败 |
| `PROVIDER_SESSION_CLOSE_FAILED` | 关闭第三方会话失败 |
| `PROVIDER_CONNECTION_FAILED` | 数字人连接失败 |
| `MIC_PERMISSION_DENIED` | 麦克风权限被拒绝 |
| `TRANSCRIPT_SAVE_FAILED` | 保存转写失败 |
| `MESSAGE_SAVE_FAILED` | 保存消息失败 |
| `NOT_IMPLEMENTED` | 接口已预留但暂未实现 |
| `INTERNAL_ERROR` | 服务端未知错误 |

---

## 3. 枚举值

### 3.1 实时会话状态

```ts
type RealtimeSessionStatus =
  | "creating"
  | "connecting"
  | "connected"
  | "listening"
  | "transcribing"
  | "thinking"
  | "speaking"
  | "interrupted"
  | "closed"
  | "failed";
```

### 3.2 消息角色

```ts
type MessageRole = "user" | "assistant" | "system";
```

### 3.3 消息来源

```ts
type MessageSource =
  | "speech_transcript"
  | "browser_speech_recognition"
  | "provider_transcript"
  | "backend_stt"
  | "llm"
  | "digital_human"
  | "manual_input";
```

### 3.4 STT 模式

```ts
type SttMode = "provider" | "browser" | "backend";
```

| 模式 | 说明 |
|---|---|
| `provider` | 使用数字人供应商返回的 transcript |
| `browser` | 使用浏览器 SpeechRecognition |
| `backend` | 前端推音频到后端，由后端做 STT |

MVP 默认使用 `provider`。若供应商无法返回 transcript，则使用 `browser`。

### 3.5 数字人连接模式

```ts
type DigitalHumanConnectionMode = "sdk" | "webrtc" | "iframe";
```

MVP 优先级：`sdk > webrtc > iframe`。

---

## 4. 实时会话接口

### 4.1 创建实时数字人会话

```http
POST /api/v1/realtime/sessions
```

#### 请求体

```json
{
  "provider": "did",
  "avatar_id": "avatar_xxx",
  "voice_id": "voice_xxx",
  "language": "zh-CN",
  "llm_provider": "provider_builtin",
  "stt_mode": "provider",
  "conversation_id": null,
  "metadata": {
    "client": "web",
    "page": "realtime_avatar"
  }
}
```

#### 请求字段说明

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `provider` | string | 是 | 数字人供应商，例如 `did`、`tavus`、`mock` |
| `avatar_id` | string | 是 | 数字人形象 ID |
| `voice_id` | string | 否 | 声音 ID |
| `language` | string | 是 | MVP 固定为 `zh-CN` |
| `llm_provider` | string | 是 | 大模型来源，MVP 可用 `provider_builtin` |
| `stt_mode` | string | 是 | `provider`、`browser`、`backend` |
| `conversation_id` | string/null | 否 | 已有对话 ID，没有则传 `null` |
| `metadata` | object | 否 | 前端附加信息 |

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000000_abc",
  "data": {
    "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
    "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
    "provider": "did",
    "provider_session_id": "provider_sess_xxx",
    "status": "connecting",
    "stt_mode": "provider",
    "connection": {
      "mode": "sdk",
      "client_token": "temporary_client_token_xxx",
      "expires_at": "2026-05-08T13:00:00Z",
      "sdk": {
        "vendor": "did",
        "init_payload": {
          "agent_id": "agent_xxx",
          "stream_id": "stream_xxx"
        }
      },
      "webrtc": null,
      "iframe": null
    },
    "created_at": "2026-05-08T12:30:00Z"
  }
}
```

---

### 4.2 SDK 连接模式响应结构

```json
{
  "connection": {
    "mode": "sdk",
    "client_token": "temporary_client_token_xxx",
    "expires_at": "2026-05-08T13:00:00Z",
    "sdk": {
      "vendor": "did",
      "init_payload": {
        "agent_id": "agent_xxx",
        "stream_id": "stream_xxx"
      }
    },
    "webrtc": null,
    "iframe": null
  }
}
```

### 4.3 WebRTC 连接模式响应结构

```json
{
  "connection": {
    "mode": "webrtc",
    "client_token": "temporary_client_token_xxx",
    "expires_at": "2026-05-08T13:00:00Z",
    "sdk": null,
    "webrtc": {
      "signaling_url": "wss://provider.example.com/realtime",
      "ice_servers": [
        {
          "urls": ["stun:stun.l.google.com:19302"]
        }
      ],
      "offer": null
    },
    "iframe": null
  }
}
```

### 4.4 iframe 连接模式响应结构

```json
{
  "connection": {
    "mode": "iframe",
    "client_token": "temporary_client_token_xxx",
    "expires_at": "2026-05-08T13:00:00Z",
    "sdk": null,
    "webrtc": null,
    "iframe": {
      "url": "https://provider.example.com/embed/session_xxx"
    }
  }
}
```

---

### 4.5 查询实时会话状态

```http
GET /api/v1/realtime/sessions/{session_id}
```

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000001_abc",
  "data": {
    "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
    "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
    "provider": "did",
    "provider_session_id": "provider_sess_xxx",
    "status": "speaking",
    "started_at": "2026-05-08T12:30:00Z",
    "last_active_at": "2026-05-08T12:31:12Z",
    "ended_at": null
  }
}
```

---

### 4.6 结束实时会话

```http
DELETE /api/v1/realtime/sessions/{session_id}
```

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000002_abc",
  "data": {
    "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
    "status": "closed",
    "ended_at": "2026-05-08T12:45:00Z"
  }
}
```

---

### 4.7 打断数字人回答

P1 接口。MVP 可先返回 `NOT_IMPLEMENTED`。

```http
POST /api/v1/realtime/sessions/{session_id}/interrupt
```

#### 请求体

```json
{
  "reason": "user_interrupt"
}
```

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000003_abc",
  "data": {
    "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
    "status": "interrupted"
  }
}
```

---

## 5. 对话与消息接口

### 5.1 保存消息

该接口用于保存用户最终语音转文字、数字人 / AI 最终回复文本、手动输入兜底文本。不建议保存每一个 partial transcript，只保存最终文本。

```http
POST /api/v1/conversations/{conversation_id}/messages
```

#### 请求体：保存用户语音转文字

```json
{
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "turn_id": "turn_001",
  "role": "user",
  "content": "我想了解一下这个产品的功能",
  "source": "provider_transcript",
  "is_final": true,
  "provider_event_id": "evt_provider_xxx",
  "started_at": "2026-05-08T12:31:00Z",
  "ended_at": "2026-05-08T12:31:05Z",
  "metadata": {
    "confidence": 0.92
  }
}
```

#### 请求体：保存数字人回复文本

```json
{
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "turn_id": "turn_001",
  "role": "assistant",
  "content": "好的，我来为你介绍这个产品的核心功能。",
  "source": "digital_human",
  "is_final": true,
  "provider_event_id": "evt_provider_reply_xxx",
  "started_at": "2026-05-08T12:31:06Z",
  "ended_at": "2026-05-08T12:31:12Z",
  "metadata": {
    "latency_ms": 1200
  }
}
```

#### 请求字段说明

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `session_id` | string | 是 | 实时会话 ID |
| `turn_id` | string | 是 | 一轮问答 ID |
| `role` | string | 是 | `user` / `assistant` / `system` |
| `content` | string | 是 | 消息内容 |
| `source` | string | 是 | 消息来源 |
| `is_final` | boolean | 是 | 是否最终文本 |
| `provider_event_id` | string/null | 否 | 第三方事件 ID |
| `started_at` | string/null | 否 | 开始时间 |
| `ended_at` | string/null | 否 | 结束时间 |
| `metadata` | object | 否 | 附加信息 |

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000004_abc",
  "data": {
    "message_id": "f0a4ad0f-c2e9-4a76-a10b-5e6d924b39f7",
    "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
    "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
    "turn_id": "turn_001",
    "created_at": "2026-05-08T12:31:13Z"
  }
}
```

---

### 5.2 获取单个对话详情

```http
GET /api/v1/conversations/{conversation_id}
```

#### Query 参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---:|---|---|
| `limit` | number | 否 | `50` | 消息条数 |
| `before` | string | 否 | null | 分页游标，传 message_id |

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000005_abc",
  "data": {
    "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
    "title": "实时数字人对话",
    "status": "active",
    "created_at": "2026-05-08T12:30:00Z",
    "updated_at": "2026-05-08T12:31:13Z",
    "messages": [
      {
        "message_id": "msg_user_001",
        "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
        "turn_id": "turn_001",
        "role": "user",
        "content": "我想了解一下这个产品的功能",
        "source": "provider_transcript",
        "is_final": true,
        "created_at": "2026-05-08T12:31:05Z"
      },
      {
        "message_id": "msg_assistant_001",
        "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
        "turn_id": "turn_001",
        "role": "assistant",
        "content": "好的，我来为你介绍这个产品的核心功能。",
        "source": "digital_human",
        "is_final": true,
        "created_at": "2026-05-08T12:31:12Z"
      }
    ],
    "has_more": false,
    "next_cursor": null
  }
}
```

---

### 5.3 获取对话列表

P1 接口。MVP 可不做页面，但接口预留。

```http
GET /api/v1/conversations
```

#### Query 参数

| 参数 | 类型 | 必填 | 默认值 |
|---|---|---:|---|
| `limit` | number | 否 | `20` |
| `cursor` | string | 否 | null |

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000006_abc",
  "data": {
    "items": [
      {
        "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
        "title": "实时数字人对话",
        "status": "active",
        "last_message": "好的，我来为你介绍这个产品的核心功能。",
        "created_at": "2026-05-08T12:30:00Z",
        "updated_at": "2026-05-08T12:31:13Z"
      }
    ],
    "has_more": false,
    "next_cursor": null
  }
}
```

---

## 6. 实时事件 WebSocket

MVP 可以先使用 HTTP 查询状态。但事件通道建议提前固定，便于后续做实时状态、实时转写、错误推送。

```http
WS /api/v1/realtime/sessions/{session_id}/events
```

### 6.1 Server → Client 统一事件格式

```json
{
  "event_id": "evt_1746700000000_xxx",
  "type": "session.status_changed",
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
  "timestamp": "2026-05-08T12:31:00Z",
  "payload": {}
}
```

### 6.2 状态变更事件

```json
{
  "event_id": "evt_001",
  "type": "session.status_changed",
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
  "timestamp": "2026-05-08T12:31:00Z",
  "payload": {
    "from": "listening",
    "to": "transcribing"
  }
}
```

### 6.3 用户转写中间结果事件

```json
{
  "event_id": "evt_002",
  "type": "transcript.partial",
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
  "timestamp": "2026-05-08T12:31:03Z",
  "payload": {
    "turn_id": "turn_001",
    "role": "user",
    "text": "我想了解一下",
    "source": "backend_stt",
    "is_final": false
  }
}
```

### 6.4 用户转写最终结果事件

```json
{
  "event_id": "evt_003",
  "type": "transcript.final",
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
  "timestamp": "2026-05-08T12:31:05Z",
  "payload": {
    "turn_id": "turn_001",
    "role": "user",
    "text": "我想了解一下这个产品的功能",
    "source": "backend_stt",
    "is_final": true,
    "confidence": 0.92
  }
}
```

### 6.5 AI 回复文本事件

```json
{
  "event_id": "evt_004",
  "type": "assistant.final",
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
  "timestamp": "2026-05-08T12:31:12Z",
  "payload": {
    "turn_id": "turn_001",
    "role": "assistant",
    "text": "好的，我来为你介绍这个产品的核心功能。",
    "source": "digital_human",
    "is_final": true
  }
}
```

### 6.6 错误事件

```json
{
  "event_id": "evt_005",
  "type": "error",
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
  "timestamp": "2026-05-08T12:31:15Z",
  "payload": {
    "code": "PROVIDER_CONNECTION_FAILED",
    "message": "数字人连接失败",
    "details": {
      "provider": "did"
    }
  }
}
```

---

## 7. 后端 STT WebSocket

P1 接口。如果 MVP 使用供应商 transcript 或浏览器 SpeechRecognition，可以先不实现。

```http
WS /api/v1/stt/stream
```

### 7.1 Client → Server：开始识别

```json
{
  "type": "stt.start",
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
  "turn_id": "turn_001",
  "language": "zh-CN",
  "audio_format": {
    "encoding": "pcm_s16le",
    "sample_rate": 16000,
    "channels": 1
  }
}
```

### 7.2 Client → Server：发送音频

音频帧使用 binary frame 发送。

```text
PCM 16-bit little-endian
sample_rate: 16000
channels: 1
```

### 7.3 Client → Server：结束识别

```json
{
  "type": "stt.stop",
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "turn_id": "turn_001"
}
```

### 7.4 Server → Client：中间识别结果

```json
{
  "type": "transcript.partial",
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
  "turn_id": "turn_001",
  "text": "我想了解一下",
  "is_final": false,
  "timestamp": "2026-05-08T12:31:03Z"
}
```

### 7.5 Server → Client：最终识别结果

```json
{
  "type": "transcript.final",
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
  "turn_id": "turn_001",
  "text": "我想了解一下这个产品的功能",
  "is_final": true,
  "confidence": 0.92,
  "timestamp": "2026-05-08T12:31:05Z"
}
```

---

## 8. 配置接口

配置接口为 P1。MVP 阶段建议通过环境变量配置 API Key，不做前端配置页。

### 8.1 获取可用供应商配置

```http
GET /api/v1/config/providers
```

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000007_abc",
  "data": {
    "digital_human": [
      {
        "provider": "did",
        "enabled": true,
        "connection_modes": ["sdk", "webrtc"],
        "default_avatar_id": "avatar_xxx",
        "default_voice_id": "voice_xxx",
        "supports_transcript": true,
        "supports_interrupt": true,
        "supports_chinese": true
      }
    ],
    "llm": [
      {
        "provider": "provider_builtin",
        "enabled": true,
        "default_model": null
      }
    ],
    "stt": [
      { "provider": "provider", "enabled": true },
      { "provider": "browser", "enabled": true },
      { "provider": "backend", "enabled": false }
    ]
  }
}
```

### 8.2 保存供应商配置

P1 接口。MVP 不建议开放给普通前端页面。

```http
POST /api/v1/config/providers
```

#### 请求体

```json
{
  "provider_type": "digital_human",
  "provider": "did",
  "api_key": "real_api_key_xxx",
  "base_url": "https://api.provider.example.com",
  "default_avatar_id": "avatar_xxx",
  "default_voice_id": "voice_xxx",
  "enabled": true
}
```

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000008_abc",
  "data": {
    "provider_type": "digital_human",
    "provider": "did",
    "enabled": true,
    "updated_at": "2026-05-08T12:35:00Z"
  }
}
```

注意：任何配置查询接口都不能返回真实 API Key。

---

## 9. 日志接口

MVP 后端内部记录即可。前端不需要直接写日志，除非出现前端侧错误。

### 9.1 前端上报错误日志

P1 接口。

```http
POST /api/v1/logs/client-events
```

#### 请求体

```json
{
  "session_id": "7d3b3cf2-1c7c-4b2f-8df0-9e5b0db0c9b1",
  "conversation_id": "ef8bd75f-36b1-4e1c-bbc5-f247e7a81e2a",
  "event_type": "client_error",
  "event_name": "mic_permission_denied",
  "payload": {
    "browser": "Chrome",
    "message": "Permission denied"
  },
  "occurred_at": "2026-05-08T12:31:00Z"
}
```

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000009_abc",
  "data": {
    "logged": true
  }
}
```

---

## 10. 健康检查接口

### 10.1 服务健康检查

```http
GET /api/v1/health
```

#### 成功响应

```json
{
  "success": true,
  "request_id": "req_1746700000010_abc",
  "data": {
    "status": "ok",
    "service": "realtime-avatar-backend",
    "version": "1.0.0",
    "time": "2026-05-08T12:30:00Z"
  }
}
```

---

## 11. MVP 必须实现接口清单

```text
GET    /api/v1/health

POST   /api/v1/realtime/sessions
GET    /api/v1/realtime/sessions/{session_id}
DELETE /api/v1/realtime/sessions/{session_id}

POST   /api/v1/conversations/{conversation_id}/messages
GET    /api/v1/conversations/{conversation_id}
```

---

## 12. MVP 可暂缓接口清单

```text
POST   /api/v1/realtime/sessions/{session_id}/interrupt
GET    /api/v1/conversations
WS     /api/v1/realtime/sessions/{session_id}/events
WS     /api/v1/stt/stream
GET    /api/v1/config/providers
POST   /api/v1/config/providers
POST   /api/v1/logs/client-events
```

---

## 13. 前端调用顺序

### 13.1 页面初始化

```text
1. 进入 RealtimeAvatarPage
2. 检查浏览器是否支持麦克风 / WebRTC
3. 请求麦克风权限
4. 用户点击“开始会话”
```

### 13.2 创建会话流程

```text
1. 前端调用 POST /api/v1/realtime/sessions
2. 后端创建第三方数字人 session
3. 后端返回 session_id、conversation_id、connection
4. 前端根据 connection.mode 初始化 SDK / WebRTC / iframe
5. 前端状态改为 connecting
6. 数字人连接成功后，状态改为 connected / listening
```

### 13.3 一轮语音对话流程

```text
1. 用户说话
2. 前端或供应商获得 partial transcript
3. 前端展示 partial transcript
4. 获得 final transcript
5. 前端调用 POST /conversations/{conversation_id}/messages 保存 user 消息
6. 数字人开始回答
7. 前端展示 AI 回复文本
8. 前端调用 POST /conversations/{conversation_id}/messages 保存 assistant 消息
9. 进入下一轮 listening
```

### 13.4 结束流程

```text
1. 用户点击结束会话
2. 前端关闭数字人 SDK / WebRTC 连接
3. 前端调用 DELETE /api/v1/realtime/sessions/{session_id}
4. 后端关闭第三方 session
5. 后端将 realtime_sessions.status 更新为 closed
6. 前端状态改为 closed
```

---

## 14. 最小闭环

```text
POST /api/v1/realtime/sessions
  ↓
前端连接数字人 SDK / WebRTC
  ↓
POST /api/v1/conversations/{conversation_id}/messages 保存用户转写
  ↓
POST /api/v1/conversations/{conversation_id}/messages 保存数字人回复
  ↓
DELETE /api/v1/realtime/sessions/{session_id}
```

MVP 阶段不要继续拆碎接口。先把创建会话、展示数字人、保存文本、结束会话稳定跑通。
