# 工程实施规范

版本：v1.0  
适用项目：实时语音对话数字人 MVP  
技术栈：Vue 3 + Vite + TypeScript + Python FastAPI  
接口基准：前后端接口契约 v1.0

---

## 1. 文档目的

本文档用于约束实时语音对话数字人 MVP 的工程实现方式，避免出现以下问题：

```text
1. 前后端目录混乱
2. API 地址和字段到处硬编码
3. 第三方数字人 API 难以联调
4. API Key 泄露到前端
5. 错误无法定位
6. 日志没有 request_id / session_id
7. 成本失控
8. MVP 范围膨胀
```

本文档优先服务 MVP，不追求一次性设计完整平台。

---

## 2. 工程原则

### 2.1 MVP 优先原则

MVP 只验证一个核心闭环：

```text
创建实时会话
  ↓
前端连接数字人
  ↓
用户语音输入
  ↓
前端展示语音转文字
  ↓
数字人实时回答
  ↓
保存对话记录
  ↓
结束会话
```

第一版不做：

```text
登录注册
权限系统
支付计费
多租户
知识库
复杂后台管理
多供应商完整兼容
自研数字人引擎
自研实时语音识别模型
```

### 2.2 后端保护密钥原则

前端不得保存、展示、传递真实第三方 API Key。

正确方式：

```text
真实 API Key
  ↓
后端 .env / 数据库加密存储
  ↓
后端创建第三方 session
  ↓
后端返回临时 client_token / connection 信息给前端
```

错误方式：

```text
前端 .env 中保存第三方 API Key
前端代码里写死 API Key
前端 localStorage 保存 API Key
```

### 2.3 Provider 可替换原则

第三方数字人 API 不允许直接写进 Vue 页面或业务接口中。

必须通过适配层：

```text
DigitalHumanAdapter
  ├── MockDigitalHumanAdapter
  ├── DidDigitalHumanAdapter
  ├── TavusDigitalHumanAdapter
  └── OtherDigitalHumanAdapter
```

前端也需要封装数字人客户端：

```text
digitalHumanClient
  ├── connect()
  ├── disconnect()
  ├── interrupt()
  ├── onStatusChange()
  ├── onTranscript()
  └── onAssistantReply()
```

---

## 3. 项目目录结构

推荐使用 monorepo。

```text
realtime-avatar/
  frontend/
    src/
      api/
        http.ts
        realtime.ts
        conversation.ts
        config.ts
      components/
        DigitalHumanStage.vue
        VoiceInputController.vue
        SpeechToTextPanel.vue
        AITranscriptPanel.vue
        SessionStatusBar.vue
      services/
        digitalHumanClient.ts
        browserSpeechRecognition.ts
        sttSocketClient.ts
      stores/
        sessionStore.ts
        transcriptStore.ts
      types/
        api.ts
      views/
        RealtimeAvatarPage.vue
      router/
      main.ts
      App.vue
    public/
    package.json
    vite.config.ts
    .env.example

  backend/
    app/
      main.py
      api/
        health.py
        realtime.py
        conversation.py
        config.py
        logs.py
        stt.py
      core/
        settings.py
        security.py
        logging.py
        errors.py
      services/
        realtime_session_service.py
        conversation_service.py
        event_log_service.py
        token_service.py
      adapters/
        digital_human/
          base.py
          mock_adapter.py
          did_adapter.py
          tavus_adapter.py
        llm/
          base.py
          mock_adapter.py
        stt/
          base.py
          mock_adapter.py
      models/
        conversation.py
        message.py
        realtime_session.py
        event_log.py
        provider_config.py
      schemas/
        api_contract.py
      db/
        session.py
        base.py
      tests/
    alembic/
    alembic.ini
    requirements.txt
    Dockerfile
    .env.example

  docs/
    架构设计文档.md
    MVP开发任务清单.md
    前后端接口契约_v1.0.md
    工程实施规范.md

  docker/
    nginx.conf
    docker-compose.yml

  scripts/
    dev_backend.sh
    dev_frontend.sh
    init_db.sh

  README.md
  .gitignore
```

---

## 4. 环境变量规范

### 4.1 根本规则

```text
1. .env 不提交 Git
2. .env.example 必须提交 Git
3. 前端只允许出现 VITE_ 开头的非敏感配置
4. 第三方 API Key 只能出现在后端环境变量中
5. 生产环境密钥不得写死在 Dockerfile、代码、前端构建产物中
```

### 4.2 前端环境变量

文件：

```text
frontend/.env.example
```

内容：

```env
VITE_APP_NAME=realtime-avatar
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_ENABLE_MOCK=false
VITE_DEFAULT_LANGUAGE=zh-CN
```

说明：

| 变量 | 说明 |
|---|---|
| `VITE_APP_NAME` | 前端应用名 |
| `VITE_API_BASE_URL` | 后端 API 地址 |
| `VITE_ENABLE_MOCK` | 是否启用前端 mock |
| `VITE_DEFAULT_LANGUAGE` | 默认语言 |

前端禁止出现：

```env
DIGITAL_HUMAN_API_KEY=xxx
OPENAI_API_KEY=xxx
TAVUS_API_KEY=xxx
DID_API_KEY=xxx
```

### 4.3 后端环境变量

文件：

```text
backend/.env.example
```

内容：

```env
APP_NAME=realtime-avatar-backend
APP_ENV=development
APP_VERSION=1.0.0

BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000

API_PREFIX=/api/v1

DATABASE_URL=sqlite:///./dev.db
REDIS_URL=

CORS_ORIGINS=http://localhost:5173

DIGITAL_HUMAN_PROVIDER=mock
DIGITAL_HUMAN_API_KEY=
DIGITAL_HUMAN_BASE_URL=
DEFAULT_AVATAR_ID=mock_avatar
DEFAULT_VOICE_ID=mock_voice

LLM_PROVIDER=provider_builtin
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=

STT_MODE=provider
STT_PROVIDER=
STT_API_KEY=
STT_BASE_URL=

SESSION_MAX_SECONDS=300
SESSION_IDLE_TIMEOUT_SECONDS=60
MAX_USER_SPEECH_SECONDS=30
MAX_ASSISTANT_REPLY_CHARS=800

LOG_LEVEL=INFO
```

### 4.4 环境变量优先级

```text
启动命令传入
  >
系统环境变量
  >
.env 文件
  >
代码默认值
```

代码默认值只能用于本地开发，不能依赖默认值跑生产环境。

---

## 5. 本地开发启动规范

### 5.1 开发环境端口

| 服务 | 地址 |
|---|---|
| 前端 | `http://localhost:5173` |
| 后端 | `http://localhost:8000` |
| API Base | `http://localhost:8000/api/v1` |

### 5.2 后端启动

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Windows PowerShell 激活虚拟环境：

```powershell
.venv\Scripts\Activate.ps1
```

健康检查：

```http
GET http://localhost:8000/api/v1/health
```

### 5.3 前端启动

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

访问：

```text
http://localhost:5173
```

### 5.4 推荐启动顺序

```text
1. 启动后端
2. 确认 /api/v1/health 正常
3. 启动前端
4. 打开实时数字人页面
5. 使用 mock provider 验证页面
6. 切换真实 provider 联调
```

---

## 6. 前后端联调规则

### 6.1 API 地址统一封装

前端所有请求必须经过：

```text
frontend/src/api/http.ts
```

禁止在 Vue 组件里直接写：

```ts
fetch("http://localhost:8000/api/v1/xxx")
```

推荐：

```ts
import { createRealtimeSession } from "@/api/realtime";
```

### 6.2 API 前缀固定

所有业务接口统一使用：

```text
/api/v1
```

不得出现：

```text
/api
/api/v2
/realtime
/backend/api
```

除非后续正式升级接口版本。

### 6.3 前端调用顺序固定

```text
1. 检查浏览器能力
2. 请求麦克风权限
3. POST /api/v1/realtime/sessions
4. 根据 connection.mode 初始化数字人连接
5. 展示实时转写
6. POST /api/v1/conversations/{conversation_id}/messages 保存用户文本
7. POST /api/v1/conversations/{conversation_id}/messages 保存数字人回复
8. DELETE /api/v1/realtime/sessions/{session_id}
```

### 6.4 接口响应处理规则

前端必须统一处理：

```ts
if (response.success) {
  // 使用 response.data
} else {
  // 使用 response.error.code 和 response.error.message
}
```

不得假设 HTTP 200 一定代表业务成功。

### 6.5 request_id 处理规则

后端每个响应必须返回：

```text
request_id
```

前端错误提示中应展示：

```text
错误编号：req_xxx
```

用于日志检索。

---

## 7. Mock Provider 规范

### 7.1 为什么必须做 Mock Provider

第三方实时数字人 API 可能存在：

```text
1. 额度限制
2. 计费较高
3. 网络不稳定
4. SDK 接入复杂
5. 测试账号不稳定
6. 中文能力需要验证
```

所以 MVP 必须提供后端 Mock Provider。

### 7.2 Mock Provider 启用方式

后端 `.env`：

```env
DIGITAL_HUMAN_PROVIDER=mock
```

创建 session 时也可以传：

```json
{
  "provider": "mock",
  "avatar_id": "mock_avatar",
  "voice_id": "mock_voice",
  "language": "zh-CN",
  "llm_provider": "provider_builtin",
  "stt_mode": "browser",
  "conversation_id": null
}
```

### 7.3 Mock Provider 返回规则

Mock Provider 必须返回符合接口契约的数据：

```json
{
  "success": true,
  "request_id": "req_mock",
  "data": {
    "session_id": "mock-session-uuid",
    "conversation_id": "mock-conversation-uuid",
    "provider": "mock",
    "provider_session_id": "mock-provider-session",
    "status": "connecting",
    "stt_mode": "browser",
    "connection": {
      "mode": "iframe",
      "client_token": "mock-token",
      "expires_at": "2026-05-08T13:00:00Z",
      "sdk": null,
      "webrtc": null,
      "iframe": {
        "url": "about:blank"
      }
    },
    "created_at": "2026-05-08T12:30:00Z"
  }
}
```

### 7.4 Mock Provider 必须支持的能力

| 能力 | 是否必须 |
|---|---|
| 创建 session | 必须 |
| 查询 session | 必须 |
| 关闭 session | 必须 |
| 返回标准 connection 结构 | 必须 |
| 模拟 transcript | 建议 |
| 模拟 assistant reply | 建议 |
| 模拟错误 | 建议 |

### 7.5 Mock 错误场景

建议支持以下测试开关：

```env
MOCK_FORCE_CREATE_SESSION_FAILED=false
MOCK_FORCE_CONNECTION_FAILED=false
MOCK_FORCE_MESSAGE_SAVE_FAILED=false
```

用于验证前端错误处理。

---

## 8. 错误处理规范

### 8.1 统一错误响应

所有后端错误统一返回：

```json
{
  "success": false,
  "request_id": "req_xxx",
  "error": {
    "code": "PROVIDER_SESSION_CREATE_FAILED",
    "message": "创建数字人实时会话失败",
    "details": {}
  }
}
```

### 8.2 错误分类

| 错误类型 | 错误码 | 前端动作 |
|---|---|---|
| 参数错误 | `VALIDATION_ERROR` | 提示用户或开发者检查参数 |
| 供应商未配置 | `PROVIDER_NOT_CONFIGURED` | 提示检查后端配置 |
| 创建会话失败 | `PROVIDER_SESSION_CREATE_FAILED` | 显示重试按钮 |
| 数字人连接失败 | `PROVIDER_CONNECTION_FAILED` | 关闭连接，允许重新开始 |
| 会话不存在 | `SESSION_NOT_FOUND` | 返回初始状态 |
| 对话不存在 | `CONVERSATION_NOT_FOUND` | 重新创建对话 |
| 麦克风权限失败 | `MIC_PERMISSION_DENIED` | 提示用户开启权限 |
| 消息保存失败 | `MESSAGE_SAVE_FAILED` | 不阻塞对话，但提示保存失败 |
| 未实现 | `NOT_IMPLEMENTED` | 隐藏对应功能或提示暂不支持 |
| 服务端未知错误 | `INTERNAL_ERROR` | 提示稍后重试并展示 request_id |

### 8.3 可重试错误

前端可以提供“重试”的错误：

```text
PROVIDER_SESSION_CREATE_FAILED
PROVIDER_CONNECTION_FAILED
MESSAGE_SAVE_FAILED
TRANSCRIPT_SAVE_FAILED
```

不可简单重试，需要用户或管理员处理：

```text
MIC_PERMISSION_DENIED
PROVIDER_NOT_CONFIGURED
VALIDATION_ERROR
```

### 8.4 错误提示标准

用户可见错误提示不要暴露底层堆栈。

推荐：

```text
数字人会话创建失败，请稍后重试。
错误编号：req_xxx
```

不推荐：

```text
HTTP 500 Traceback...
Provider returned invalid api key...
```

---

## 9. 日志规范

### 9.1 后端日志必须包含字段

后端日志至少包含：

```text
timestamp
level
request_id
session_id
conversation_id
provider
provider_session_id
event_name
latency_ms
error_code
error_message
```

### 9.2 第三方 API 调用日志

调用第三方数字人 API 时必须记录：

```text
request_id
provider
endpoint
status_code
latency_ms
success
error_code
error_message
```

禁止记录：

```text
api_key
client_secret
access_token
完整 Authorization header
```

### 9.3 前端日志

前端最少记录：

```text
session_id
conversation_id
page
browser
event_name
error_message
request_id
```

MVP 阶段前端日志可以只打印在 console。  
P1 阶段可通过接口上报：

```http
POST /api/v1/logs/client-events
```

### 9.4 关键事件日志

必须记录：

| 事件 | 说明 |
|---|---|
| `session.create.start` | 开始创建会话 |
| `session.create.success` | 会话创建成功 |
| `session.create.failed` | 会话创建失败 |
| `session.connect.success` | 前端连接成功，可由前端上报 |
| `session.closed` | 会话关闭 |
| `message.save.success` | 消息保存成功 |
| `message.save.failed` | 消息保存失败 |
| `provider.request.failed` | 第三方 API 调用失败 |

---

## 10. 浏览器兼容规范

### 10.1 MVP 支持范围

MVP 只保证：

```text
Chrome 桌面端最新版
Edge 桌面端最新版，视 SDK 支持情况
```

暂不保证：

```text
Safari
Firefox
iOS 浏览器
Android 浏览器
微信内置浏览器
```

### 10.2 前端启动前检测

进入实时对话页面前必须检测：

```ts
navigator.mediaDevices
navigator.mediaDevices.getUserMedia
window.RTCPeerConnection
window.WebSocket
```

若缺少能力，直接提示：

```text
当前浏览器不支持实时语音数字人功能，请使用 Chrome 桌面版。
```

### 10.3 麦克风权限处理

前端必须区分：

```text
用户拒绝权限
浏览器不支持
设备没有麦克风
页面非 HTTPS
```

提示示例：

```text
无法访问麦克风，请检查浏览器权限或使用 HTTPS 页面访问。
```

### 10.4 HTTPS 要求

生产和公网演示必须使用 HTTPS。

原因：

```text
1. getUserMedia 通常要求安全上下文
2. WebRTC 正式环境需要安全上下文
3. 第三方 SDK 可能要求 HTTPS
```

本地开发可使用：

```text
localhost
```

---

## 11. 成本限制规范

### 11.1 默认限制

MVP 默认限制：

| 项目 | 默认值 |
|---|---:|
| 单次会话最长时间 | 300 秒 |
| 空闲自动断开 | 60 秒 |
| 单次用户语音最长时间 | 30 秒 |
| AI 回复最大字符数 | 800 字 |
| 开发环境默认 Provider | `mock` |
| 生产环境是否允许 mock | 不允许 |

### 11.2 后端强制限制

后端必须校验：

```text
1. session 是否超过最大时长
2. session 是否长时间无活动
3. content 是否超过最大长度
4. provider 是否启用
```

即使前端做了限制，后端也必须再限制一次。

### 11.3 空闲关闭规则

如果会话超过以下时间没有用户输入或数字人回答：

```text
SESSION_IDLE_TIMEOUT_SECONDS=60
```

后端应将会话标记为：

```text
closed
```

并尽量调用第三方 API 关闭真实会话。

### 11.4 开发环境防烧钱规则

开发环境默认：

```env
DIGITAL_HUMAN_PROVIDER=mock
```

切换真实 Provider 必须手动修改：

```env
DIGITAL_HUMAN_PROVIDER=did
```

不允许默认使用真实付费 Provider。

---

## 12. 数据库与迁移规范

### 12.1 MVP 数据库选择

开发环境：

```text
SQLite
```

生产或演示环境建议：

```text
PostgreSQL
```

### 12.2 迁移工具

建议从 MVP 开始使用 Alembic。

原因：

```text
1. 后续表结构一定会调整
2. 方便多人协作
3. 避免手动改库导致环境不一致
```

### 12.3 表结构最小集

MVP 至少包含：

```text
conversations
messages
realtime_sessions
event_logs
```

P1 再增加：

```text
provider_configs
usage_records
```

---

## 13. 状态管理规范

### 13.1 前端状态

前端状态最小集：

```text
idle
creating
connecting
connected
listening
transcribing
thinking
speaking
failed
closed
```

### 13.2 状态来源

| 状态 | 来源 |
|---|---|
| `creating` | 前端调用创建 session 时 |
| `connecting` | 后端返回 connection 后 |
| `connected` | SDK / WebRTC 连接成功 |
| `listening` | 数字人准备接收用户语音 |
| `transcribing` | 正在识别用户语音 |
| `thinking` | 等待 AI / 数字人回复 |
| `speaking` | 数字人正在回答 |
| `failed` | 任意关键错误 |
| `closed` | 用户或后端关闭 session |

### 13.3 后端状态

后端状态必须与接口契约保持一致：

```text
creating
connecting
connected
listening
transcribing
thinking
speaking
interrupted
closed
failed
```

---

## 14. 安全规范

### 14.1 禁止行为

```text
1. 前端保存真实 API Key
2. localStorage 保存敏感 token
3. 日志打印 Authorization header
4. 把 .env 提交 Git
5. 把供应商完整错误堆栈直接返回前端
6. 生产环境开启 mock provider
```

### 14.2 Token 策略

后端返回给前端的 `client_token` 必须是临时 token。

要求：

```text
1. 有过期时间
2. 只绑定当前 session
3. 不等同于真实 API Key
4. 不可长期复用
```

---

## 15. 测试规范

### 15.1 MVP 必测项

| 测试项 | 验收标准 |
|---|---|
| 健康检查 | `/api/v1/health` 返回成功 |
| 创建 Mock Session | 返回标准 connection |
| 创建真实 Session | 能返回第三方连接信息 |
| 前端麦克风权限 | 允许 / 拒绝都有正确提示 |
| 数字人连接 | 前端能进入 connected |
| 用户转写展示 | 页面能显示用户语音转文字 |
| 保存用户消息 | 数据库有 user message |
| 保存数字人回复 | 数据库有 assistant message |
| 结束会话 | session 状态变成 closed |
| 创建失败 | 前端有明确错误提示 |
| 消息保存失败 | 不阻塞当前对话 |

### 15.2 不进入 MVP 的测试

```text
多人并发压测
大规模稳定性测试
多租户权限测试
支付安全测试
知识库召回测试
移动端兼容测试
```

---

## 16. 部署规范

### 16.1 MVP 部署形态

推荐：

```text
frontend 静态文件
  ↓
Nginx
  ↓
backend FastAPI Docker 容器
  ↓
SQLite / PostgreSQL
```

### 16.2 生产演示要求

公网演示必须满足：

```text
1. HTTPS
2. 后端健康检查可访问
3. 前端能访问后端 API
4. CORS 配置正确
5. API Key 不在前端构建产物中
6. DIGITAL_HUMAN_PROVIDER 不为 mock
```

### 16.3 Docker 建议

后端必须支持 Docker 启动。

最小命令：

```bash
docker build -t realtime-avatar-backend .
docker run --env-file .env -p 8000:8000 realtime-avatar-backend
```

---

## 17. MVP 验收标准

### 17.1 技术验收

MVP 通过条件：

```text
1. 前端可以打开实时数字人页面
2. 浏览器可以申请麦克风权限
3. 前端可以调用后端创建实时 session
4. 后端不会暴露真实第三方 API Key
5. 前端可以连接数字人 SDK / WebRTC / iframe
6. 用户可以说话
7. 页面可以展示用户语音转文字
8. 数字人可以实时语音或视频回答
9. 页面可以展示数字人回复文本
10. 用户消息和数字人回复可以保存到数据库
11. 用户可以结束会话
12. 后端可以记录关键日志
```

### 17.2 产品验收

非开发人员应能完成：

```text
1. 打开页面
2. 点击开始会话
3. 对数字人说一句话
4. 看到自己的语音文字
5. 听到或看到数字人回答
6. 结束会话
```

### 17.3 工程验收

代码提交前必须满足：

```text
1. 前端无 TypeScript 阻断错误
2. 后端 Pydantic Schema 与接口文档一致
3. Mock Provider 可用
4. .env.example 完整
5. README 包含本地启动方式
6. API Key 未出现在前端代码中
7. 关键接口返回 request_id
8. 错误响应格式统一
```

---

## 18. 开发优先级建议

### 18.1 第一优先级

```text
1. 建立 monorepo 项目结构
2. 放入接口契约和类型文件
3. 实现 FastAPI health
4. 实现 Mock Provider
5. 实现创建 session 接口
6. 前端打通创建 session 流程
```

### 18.2 第二优先级

```text
1. 接入真实数字人 Provider
2. 前端连接 SDK / WebRTC
3. 显示数字人画面
4. 麦克风权限和录音状态
5. 展示语音转文字
6. 保存用户和 assistant 消息
```

### 18.3 第三优先级

```text
1. 错误处理完善
2. 日志字段完善
3. 会话超时关闭
4. 前端兼容检测
5. 部署到 HTTPS 环境
```

---

## 19. 最终结论

本项目 MVP 的工程实施核心不是“做很多功能”，而是保证下面这条链路稳定、可调试、可扩展：

```text
前端创建会话
  ↓
后端保护密钥并创建第三方 session
  ↓
前端连接实时数字人
  ↓
用户语音输入
  ↓
前端展示转写
  ↓
数字人回答
  ↓
消息入库
  ↓
会话关闭
```

在这条链路稳定之前，不应投入大量时间做登录、后台、支付、知识库、多供应商完整兼容等功能。
