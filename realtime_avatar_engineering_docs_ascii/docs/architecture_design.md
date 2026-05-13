# 实时语音对话数字人项目架构设计文档

## 1. 项目定位

项目目标不是自研数字人引擎，而是做一个：

> 基于 Vue 前端 + Python FastAPI 后端的实时语音对话数字人系统，支持调用第三方实时数字人 API 和大模型 API，并在前端展示用户语音转文字结果。

核心闭环：

```text
用户说话
  ↓
前端采集麦克风
  ↓
实时语音转文字并展示
  ↓
大模型生成回复
  ↓
数字人实时语音 / 视频回答
  ↓
前端展示 AI 回复文本与数字人画面
```

---

## 2. 总体架构

### 2.1 架构原则

| 原则 | 说明 |
|---|---|
| 不自研数字人引擎 | 数字人形象、口型、TTS、渲染优先交给第三方 |
| Python 后端做会话中控 | 不直接承担所有音视频流转发 |
| Vue 前端承担实时交互 | 麦克风、视频流、状态展示、字幕展示 |
| API Key 不进前端 | 后端负责保存密钥、创建临时 token |
| Provider 可替换 | 数字人、大模型、STT 都用适配器封装 |
| MVP 优先跑通链路 | 先完成单数字人、单模型、单会话闭环 |

### 2.2 系统架构图

```text
┌────────────────────────────────────┐
│              Vue 前端              │
│                                    │
│  数字人视频区                       │
│  麦克风控制                         │
│  实时语音转文字展示                 │
│  AI 回复文本展示                    │
│  会话状态展示                       │
└────────────────────────────────────┘
                  │
                  │ HTTPS / WebSocket
                  ▼
┌────────────────────────────────────┐
│          Python FastAPI 后端        │
│                                    │
│  Realtime Session Service           │
│  Digital Human Adapter              │
│  LLM Adapter                        │
│  STT Adapter                        │
│  Token Service                      │
│  Conversation Service               │
│  Event Log Service                  │
└────────────────────────────────────┘
        │                    │
        │                    │
        ▼                    ▼
┌──────────────────┐   ┌──────────────────┐
│  实时数字人 API   │   │   大模型 API      │
│  WebRTC / SDK     │   │   LLM / Agent     │
└──────────────────┘   └──────────────────┘
        │
        │ WebRTC / Streaming
        ▼
┌────────────────────────────────────┐
│              Vue 前端              │
│        播放数字人实时音视频流       │
└────────────────────────────────────┘
```

---

## 3. 技术选型

### 3.1 前端技术栈

| 技术 | 用途 |
|---|---|
| Vue 3 | 前端主框架 |
| Vite | 构建工具 |
| TypeScript | 类型约束 |
| Pinia | 状态管理 |
| WebRTC | 实时音视频连接 |
| WebSocket | 状态事件、实时转写、后端推送 |
| MediaDevices API | 麦克风权限与音频采集 |
| Element Plus / Naive UI | 后台和基础 UI |
| Axios / Fetch | HTTP 请求 |

### 3.2 后端技术栈

| 技术 | 用途 |
|---|---|
| Python 3.11+ | 后端语言 |
| FastAPI | API 服务 |
| Pydantic | 参数校验 |
| SQLAlchemy | ORM |
| PostgreSQL | 正式数据库 |
| SQLite | MVP 本地开发可用 |
| Redis | 会话状态、任务缓存，可选 |
| httpx | 调用第三方 API |
| WebSocket | 实时状态推送 / STT 音频流 |
| Uvicorn / Gunicorn | 服务运行 |

### 3.3 第三方实时数字人 API 选型要求

必须选择支持实时对话的数字人 API，而不是普通“文本生成视频”API。

硬性要求：

| 能力 | 是否必须 |
|---|---|
| 支持实时视频对话 | 必须 |
| 支持 WebRTC / Streaming / SDK | 必须 |
| 支持前端嵌入 | 必须 |
| 支持中文语音识别 / 中文回复 | 必须 |
| 支持 transcript 或事件回调 | 强烈建议 |
| 支持自定义大模型 | 强烈建议 |
| 支持打断 | 第二阶段需要 |
| 支持低延迟 | 必须 |

---

## 4. 前端模块设计

### 4.1 前端模块总览

```text
src/
  api/
    realtime.ts
    conversation.ts
    config.ts

  components/
    DigitalHumanStage.vue
    VoiceInputController.vue
    SpeechToTextPanel.vue
    AITranscriptPanel.vue
    SessionStatusBar.vue
    ProviderConfigPanel.vue
    ConversationHistory.vue

  stores/
    sessionStore.ts
    transcriptStore.ts
    configStore.ts

  services/
    webrtcService.ts
    speechRecognitionService.ts
    sttSocketService.ts
    digitalHumanSdkService.ts

  views/
    RealtimeAvatarPage.vue
    ConfigPage.vue
    HistoryPage.vue
```

### 4.2 核心页面：实时数字人对话页

```text
┌────────────────────────────────────┐
│            数字人视频区域           │
│        WebRTC Video / SDK View      │
└────────────────────────────────────┘

┌────────────────────────────────────┐
│ 状态：连接中 / 聆听中 / 思考中 / 回答中 │
└────────────────────────────────────┘

┌────────────────────────────────────┐
│ 用户语音转文字                      │
│ “我想了解一下你们的产品功能……”     │
└────────────────────────────────────┘

┌────────────────────────────────────┐
│ 数字人回复文字                      │
│ “好的，我来为你介绍……”             │
└────────────────────────────────────┘

┌────────────────────────────────────┐
│ [开始说话] [停止] [打断] [静音] [结束会话] │
└────────────────────────────────────┘
```

### 4.3 前端模块职责

#### DigitalHumanStage

负责数字人音视频展示。

功能：

```text
1. 挂载视频流
2. 初始化第三方 SDK
3. 处理 WebRTC remote stream
4. 显示连接状态
5. 处理断线、重连、销毁
```

#### VoiceInputController

负责麦克风控制。

功能：

```text
1. 请求麦克风权限
2. 开始 / 停止录音
3. 静音 / 取消静音
4. 检测音量
5. 控制用户是否正在说话
```

#### SpeechToTextPanel

负责展示用户语音转文字。

功能：

```text
1. 展示实时中间结果
2. 展示最终转写结果
3. 区分用户原话和修正文本
4. 支持转写失败提示
5. 支持手动编辑文本，可选
```

语音识别来源优先级：

| 优先级 | 来源 | 说明 |
|---|---|---|
| 1 | 数字人平台 transcript | 最省链路，优先使用 |
| 2 | 后端实时 STT | 正式版推荐 |
| 3 | 浏览器 SpeechRecognition | MVP 快速验证可用 |

#### AITranscriptPanel

负责展示数字人 / AI 的回复文字。

功能：

```text
1. 展示 AI 正在思考
2. 展示 AI 回复文本
3. 支持流式文本展示，可选
4. 保存回复到对话记录
```

#### SessionStatusBar

负责展示实时会话状态。

状态建议：

```text
idle              未开始
creating_session  创建会话中
connecting        连接数字人中
listening         正在聆听用户
transcribing      正在转写
thinking          AI 思考中
speaking          数字人回答中
interrupted       已打断
failed            失败
closed            会话结束
```

#### ProviderConfigPanel

负责配置供应商。

功能：

```text
1. 选择数字人供应商
2. 选择大模型供应商
3. 配置数字人形象 ID
4. 配置声音 ID
5. 配置语言
6. 配置是否启用后端 STT
```

---

## 5. 后端模块设计

### 5.1 后端目录结构

```text
backend/
  app/
    main.py

    api/
      realtime.py
      conversation.py
      config.py
      stt.py
      health.py

    core/
      settings.py
      security.py
      logging.py

    services/
      realtime_session_service.py
      conversation_service.py
      token_service.py
      event_log_service.py

    adapters/
      digital_human/
        base.py
        did_adapter.py
        tavus_adapter.py
        mock_adapter.py

      llm/
        base.py
        openai_adapter.py
        qwen_adapter.py
        zhipu_adapter.py
        mock_adapter.py

      stt/
        base.py
        browser_adapter.py
        realtime_stt_adapter.py
        mock_adapter.py

    models/
      conversation.py
      message.py
      realtime_session.py
      provider_config.py
      event_log.py

    schemas/
      realtime.py
      conversation.py
      config.py

    db/
      session.py
      migrations/
```

### 5.2 后端核心模块

#### RealtimeSessionService

职责：

```text
1. 创建实时数字人会话
2. 调用数字人 Provider 获取 session_id / token / stream_url
3. 保存会话状态
4. 结束会话
5. 查询会话状态
```

#### DigitalHumanAdapter

职责：

```text
1. 屏蔽不同数字人 API 差异
2. 统一创建会话
3. 统一关闭会话
4. 统一发送文本 / 音频指令
5. 统一接收 transcript / event
```

统一接口：

```text
create_session()
close_session()
send_user_text()
interrupt()
get_session_status()
```

#### LLMAdapter

职责：

```text
1. 调用外部大模型
2. 支持普通回复
3. 支持流式回复，可选
4. 统一模型参数
5. 控制上下文长度
```

统一接口：

```text
generate_reply()
stream_reply()
```

#### STTAdapter

职责：

```text
1. 接收音频流
2. 调用实时 STT 服务
3. 返回中间转写结果
4. 返回最终转写结果
```

#### TokenService

职责：

```text
1. 后端保存真实 API Key
2. 给前端签发短期 token
3. 控制 token 过期时间
4. 防止前端直接暴露主密钥
```

#### ConversationService

职责：

```text
1. 创建会话记录
2. 保存用户转写文本
3. 保存 AI 回复文本
4. 保存媒体会话信息
5. 查询历史记录
```

#### EventLogService

职责：

```text
1. 记录会话创建失败
2. 记录 WebRTC 连接失败
3. 记录 STT 失败
4. 记录 LLM 延迟
5. 记录数字人响应耗时
```

---

## 6. 实时通信链路设计

### 6.1 推荐链路：前端直连数字人实时服务

```text
1. Vue 前端请求后端创建实时会话
2. FastAPI 后端调用数字人 API 创建 session
3. 数字人 API 返回 client_token / session_id / stream 配置
4. 后端返回临时连接信息给前端
5. Vue 前端通过 SDK / WebRTC 连接数字人服务
6. 用户说话
7. 数字人服务处理语音、LLM、TTS、渲染
8. 前端播放数字人实时视频
9. 前端展示 transcript
10. 后端保存对话记录
```

优点：

```text
延迟低
后端压力小
实现快
适合 MVP
```

缺点：

```text
依赖供应商能力
对厂商 SDK 绑定较强
高级控制能力有限
```

### 6.2 备选链路：后端接管 STT + LLM

```text
用户麦克风
  ↓
Vue 前端 WebSocket 推送音频流
  ↓
FastAPI WebSocket
  ↓
实时 STT API
  ↓
LLM API
  ↓
数字人 API
  ↓
WebRTC 视频流返回前端
```

优点：

```text
可控性更强
模型可替换
便于接知识库
便于保存完整对话
```

缺点：

```text
开发复杂
延迟更高
后端压力更大
音频编码处理复杂
```

### 6.3 语音转文字链路

MVP 方案：

```text
数字人 API transcript
  ↓
前端 SpeechToTextPanel 展示
  ↓
后端保存最终文本
```

兜底方案：

```text
浏览器 SpeechRecognition
  ↓
前端展示中间结果
  ↓
最终文本提交后端保存
```

正式方案：

```text
前端麦克风
  ↓
WebSocket 音频流
  ↓
后端 STTAdapter
  ↓
实时 STT API
  ↓
前端展示中间结果 / 最终结果
```

---

## 7. API 接口设计

### 7.1 实时会话接口

#### 创建实时会话

```http
POST /api/realtime/sessions
```

请求：

```json
{
  "provider": "did",
  "avatar_id": "avatar_xxx",
  "voice_id": "voice_xxx",
  "language": "zh-CN",
  "llm_provider": "openai",
  "conversation_id": null
}
```

响应：

```json
{
  "session_id": "sess_xxx",
  "conversation_id": "conv_xxx",
  "provider": "did",
  "client_token": "temporary_token",
  "stream_config": {
    "type": "webrtc",
    "url": "xxx",
    "ice_servers": []
  },
  "expires_at": "2026-05-07T12:30:00Z"
}
```

#### 查询实时会话状态

```http
GET /api/realtime/sessions/{session_id}
```

响应：

```json
{
  "session_id": "sess_xxx",
  "status": "speaking",
  "started_at": "2026-05-07T12:00:00Z",
  "last_active_at": "2026-05-07T12:01:10Z"
}
```

#### 结束实时会话

```http
DELETE /api/realtime/sessions/{session_id}
```

响应：

```json
{
  "success": true
}
```

#### 打断数字人回答

```http
POST /api/realtime/sessions/{session_id}/interrupt
```

响应：

```json
{
  "success": true,
  "status": "interrupted"
}
```

### 7.2 转写接口

#### 保存用户转写文本

```http
POST /api/conversations/{conversation_id}/messages
```

请求：

```json
{
  "role": "user",
  "content": "我想了解一下这个产品的功能",
  "source": "speech_transcript",
  "session_id": "sess_xxx"
}
```

响应：

```json
{
  "message_id": "msg_xxx",
  "created_at": "2026-05-07T12:01:00Z"
}
```

#### 实时 STT WebSocket，可选

```http
WS /api/stt/stream?session_id=sess_xxx
```

事件格式：

```json
{
  "type": "partial_transcript",
  "text": "我想了解一下",
  "is_final": false
}
```

```json
{
  "type": "final_transcript",
  "text": "我想了解一下这个产品的功能",
  "is_final": true
}
```

### 7.3 对话记录接口

#### 获取会话详情

```http
GET /api/conversations/{conversation_id}
```

响应：

```json
{
  "conversation_id": "conv_xxx",
  "title": "实时数字人对话",
  "messages": [
    {
      "role": "user",
      "content": "我想了解一下这个产品的功能",
      "source": "speech_transcript",
      "created_at": "2026-05-07T12:01:00Z"
    },
    {
      "role": "assistant",
      "content": "好的，我来为你介绍。",
      "source": "digital_human",
      "created_at": "2026-05-07T12:01:05Z"
    }
  ]
}
```

### 7.4 配置接口

#### 保存供应商配置

```http
POST /api/config/providers
```

请求：

```json
{
  "provider_type": "digital_human",
  "provider_name": "did",
  "api_key": "encrypted_api_key",
  "default_avatar_id": "avatar_xxx",
  "default_voice_id": "voice_xxx",
  "enabled": true
}
```

#### 获取供应商配置

```http
GET /api/config/providers
```

响应：

```json
{
  "digital_human": [
    {
      "provider_name": "did",
      "enabled": true,
      "default_avatar_id": "avatar_xxx"
    }
  ],
  "llm": [
    {
      "provider_name": "openai",
      "enabled": true,
      "default_model": "xxx"
    }
  ]
}
```

注意：响应中不能返回真实 API Key。

---

## 8. 数据库表设计

### 8.1 conversations

| 字段 | 类型 | 说明 |
|---|---|---|
| id | UUID | 会话 ID |
| title | varchar | 会话标题 |
| status | varchar | active / closed |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

### 8.2 messages

| 字段 | 类型 | 说明 |
|---|---|---|
| id | UUID | 消息 ID |
| conversation_id | UUID | 会话 ID |
| session_id | UUID | 实时会话 ID |
| role | varchar | user / assistant / system |
| content | text | 消息文本 |
| source | varchar | speech_transcript / llm / digital_human |
| is_final | boolean | 是否最终文本 |
| created_at | datetime | 创建时间 |

### 8.3 realtime_sessions

| 字段 | 类型 | 说明 |
|---|---|---|
| id | UUID | 内部 session ID |
| provider_session_id | varchar | 第三方 session ID |
| conversation_id | UUID | 对话 ID |
| provider_name | varchar | 数字人供应商 |
| avatar_id | varchar | 数字人形象 ID |
| voice_id | varchar | 声音 ID |
| language | varchar | 语言 |
| status | varchar | creating / connected / speaking / closed / failed |
| started_at | datetime | 开始时间 |
| ended_at | datetime | 结束时间 |
| last_active_at | datetime | 最后活跃时间 |

### 8.4 provider_configs

| 字段 | 类型 | 说明 |
|---|---|---|
| id | UUID | 配置 ID |
| provider_type | varchar | digital_human / llm / stt |
| provider_name | varchar | did / tavus / openai / qwen 等 |
| api_key_encrypted | text | 加密后的 API Key |
| base_url | varchar | API 地址 |
| default_model | varchar | 默认模型 |
| default_avatar_id | varchar | 默认数字人 |
| default_voice_id | varchar | 默认声音 |
| enabled | boolean | 是否启用 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

### 8.5 event_logs

| 字段 | 类型 | 说明 |
|---|---|---|
| id | UUID | 日志 ID |
| session_id | UUID | 实时会话 ID |
| event_type | varchar | connect / stt / llm / digital_human / error |
| event_name | varchar | 具体事件名 |
| payload | json | 事件数据 |
| latency_ms | int | 延迟 |
| error_message | text | 错误信息 |
| created_at | datetime | 创建时间 |

---

## 9. 状态机设计

### 9.1 会话状态机

```text
idle
  ↓
creating_session
  ↓
connecting
  ↓
connected
  ↓
listening
  ↓
transcribing
  ↓
thinking
  ↓
speaking
  ↓
listening
```

异常路径：

```text
任何状态
  ↓
failed
  ↓
reconnecting / closed
```

### 9.2 前端 UI 状态

| 状态 | 用户看到的提示 |
|---|---|
| idle | 点击开始会话 |
| creating_session | 正在创建数字人会话 |
| connecting | 正在连接数字人 |
| connected | 已连接 |
| listening | 请开始说话 |
| transcribing | 正在识别语音 |
| thinking | 正在思考 |
| speaking | 数字人正在回答 |
| failed | 连接失败，请重试 |
| closed | 会话已结束 |

---

## 10. MVP 版本边界

### 10.1 V0.1 必须实现

```text
1. Vue 实时对话页面
2. FastAPI 创建实时数字人会话
3. 接入 1 个实时数字人 Provider
4. 前端播放数字人实时视频
5. 麦克风权限申请与录音状态控制
6. 用户语音转文字展示
7. AI / 数字人回复文字展示
8. 保存基础对话记录
9. 会话结束
10. 基础错误提示
```

### 10.2 V0.1 暂不实现

```text
1. 登录注册
2. 多用户权限
3. 支付系统
4. 多租户
5. 多数字人平台完整兼容
6. 自研数字人渲染
7. 自研语音识别模型
8. 知识库问答
9. 复杂后台管理
10. 高级报表
11. 长期记忆
12. 情绪识别
13. 表情控制
14. 多人视频会议
```

### 10.3 V0.2 增强项

```text
1. 打断数字人回答
2. 断线重连
3. Provider 配置页面
4. 多模型切换
5. 后端实时 STT
6. 错误日志页面
7. 对话历史页面
8. 延迟统计
```

### 10.4 V0.3 增强项

```text
1. 多数字人 Provider
2. 多 LLM Provider
3. 知识库接入
4. 角色人格配置
5. 声音选择
6. 数字人形象选择
7. 生产级鉴权
8. 计费与用量统计
```

---

## 11. 风险控制

### 11.1 实时延迟风险

风险：

```text
语音采集
语音识别
LLM 回复
TTS
数字人口型同步
视频渲染
网络传输
```

控制措施：

```text
1. MVP 优先使用端到端实时数字人平台
2. 不在第一版自建 STT → LLM → TTS → Avatar 全链路
3. 前端展示明确状态：聆听中、思考中、回答中
4. 记录每一轮 latency_ms
5. 限制单次用户语音时长
6. 限制 LLM 最大输出长度
```

### 11.2 数字人 API 选型风险

风险：很多 API 只支持异步生成视频，不支持实时对话。

控制措施：

```text
1. 是否支持 WebRTC / Streaming
2. 是否支持中文
3. 是否支持实时 transcript
4. 是否支持前端 Vue 接入
5. 是否支持打断
6. 是否支持外部 LLM
7. 是否有稳定 SDK
8. 是否有并发限制
```

### 11.3 浏览器兼容风险

控制措施：

```text
1. MVP 优先支持 Chrome 桌面端
2. 首屏做环境检测
3. 不满足条件时提示用户更换浏览器
4. SpeechRecognition 只作为兜底，不作为唯一生产方案
5. 正式版使用后端 STT 或供应商 transcript
```

### 11.4 API Key 泄露风险

控制措施：

```text
1. API Key 只保存在后端
2. 数据库存储时加密
3. 前端只拿短期 client token
4. token 设置过期时间
5. 后端按用户 / 会话限制调用次数
```

### 11.5 成本失控风险

控制措施：

```text
1. 限制单次会话时长
2. 限制每日调用次数
3. 空闲自动断开
4. 记录 provider 调用量
5. 开发环境使用 mock provider
6. 长文本回复做长度限制
```

### 11.6 供应商绑定风险

控制措施：

```text
1. 后端使用 DigitalHumanAdapter
2. 前端使用 digitalHumanSdkService 封装 SDK
3. 统一 session 返回结构
4. 统一 transcript 事件格式
5. 统一错误码
```

---

## 12. 推荐 MVP 实施顺序

### 阶段 1：技术验证

目标：验证实时数字人 API 能否在 Vue 中跑通。

```text
1. 选择一个实时数字人 Provider
2. 创建测试 API Key
3. Vue 页面接入 SDK / WebRTC
4. 能看到数字人视频流
5. 能进行一轮语音对话
```

验收：

```text
用户说一句话，数字人能语音回答，前端能看到画面。
```

### 阶段 2：后端会话中控

目标：API Key 不暴露到前端。

```text
1. FastAPI 创建实时 session
2. 后端调用数字人 API
3. 后端返回临时连接信息
4. 前端用临时 token 建立连接
5. 会话结束时通知后端
```

验收：

```text
前端不保存真实 API Key，也能创建数字人会话。
```

### 阶段 3：语音转文字展示

目标：前端展示用户说的话。

```text
1. 优先读取数字人 Provider transcript
2. 没有 transcript 时接浏览器 SpeechRecognition
3. 展示 partial transcript
4. 展示 final transcript
5. 保存 final transcript 到数据库
```

### 阶段 4：对话记录与日志

目标：可追踪、可排错。

```text
1. 保存用户文本
2. 保存 AI 回复文本
3. 保存 session 状态
4. 保存错误日志
5. 保存延迟统计
```

---

## 13. 最终架构结论

推荐架构：

> Vue 前端负责实时交互和音视频展示，FastAPI 后端负责会话创建、密钥保护、Provider 适配、记录保存。数字人实时渲染、语音合成和低延迟音视频能力优先依赖第三方实时数字人 API。

第一版最小闭环：

```text
创建实时会话
  ↓
前端连接数字人
  ↓
用户说话
  ↓
前端展示语音转文字
  ↓
数字人实时回答
  ↓
保存对话记录
```

最关键的技术决策：

```text
不要把第一版做成自研实时数字人管线。
先做第三方实时数字人 API 的稳定接入层。
```
