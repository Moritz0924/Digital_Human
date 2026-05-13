# 实时语音对话数字人 MVP 开发任务清单

## 0. 总体优先级结论

MVP 优先级不是：

```text
先做漂亮界面 → 再接 API
```

而应该是：

```text
先验证实时数字人 API → 再做前后端主链路 → 最后补界面和记录
```

因为这个项目最大的风险不在 Vue，也不在 FastAPI，而在：

```text
第三方数字人 API 是否真的支持低延迟实时语音对话、Vue 接入、中文、转写文字返回。
```

---

## 1. MVP 优先级分级

### P0：必须完成，否则 MVP 不成立

| 编号 | 任务 | 说明 |
|---|---|---|
| P0-1 | 选定 1 个实时数字人 API | 必须支持实时语音对话 |
| P0-2 | Vue 页面能接入数字人实时视频 | 能看到数字人画面 |
| P0-3 | 用户能通过麦克风说话 | 能完成语音输入 |
| P0-4 | 数字人能实时语音回答 | 完成核心闭环 |
| P0-5 | 前端能显示语音转文字 | 展示用户说了什么 |
| P0-6 | FastAPI 能创建实时会话 | API Key 不暴露给前端 |
| P0-7 | 保存基础对话记录 | user transcript + assistant reply |
| P0-8 | 基础错误提示 | 连接失败、麦克风失败、API 失败 |

### P1：MVP 增强，建议做

| 编号 | 任务 | 说明 |
|---|---|---|
| P1-1 | 打断数字人回答 | 用户可以中断长回答 |
| P1-2 | 会话重连 | WebRTC 断开后可恢复 |
| P1-3 | Provider 配置页 | 可配置 API Key、avatar_id、voice_id |
| P1-4 | 对话历史页 | 查看历史对话 |
| P1-5 | 日志记录 | 方便排查问题 |
| P1-6 | 延迟统计 | 记录 STT、LLM、数字人响应耗时 |
| P1-7 | 后端 STT 方案 | 替代浏览器 SpeechRecognition |

### P2：后续版本，不进第一版

| 编号 | 任务 | 说明 |
|---|---|---|
| P2-1 | 多数字人供应商 | D-ID / Tavus / HeyGen 等统一适配 |
| P2-2 | 多大模型切换 | OpenAI / 通义 / 智谱 / Claude |
| P2-3 | 知识库问答 | RAG 检索增强 |
| P2-4 | 用户登录权限 | 多用户系统 |
| P2-5 | 用量计费 | 按分钟 / 次数统计 |
| P2-6 | 后台管理系统 | 供应商、会话、日志、用量管理 |
| P2-7 | 数字人形象管理 | 多形象、多声音切换 |
| P2-8 | 生产级监控告警 | Sentry / Prometheus 等 |

---

## 2. 第三方 API 调研任务

这是第一优先级，不能跳过。

### 2.1 调研目标

确认是否有合适 API 能满足：

```text
实时语音输入
实时数字人视频输出
中文语音对话
前端可嵌入
可获取转写文本
API Key 不暴露
Vue 可接入
```

### 2.2 调研任务清单

| 优先级 | 任务 | 产出 |
|---|---|---|
| P0 | 确认候选数字人 API | API 候选表 |
| P0 | 验证是否支持实时对话 | 是否支持 WebRTC / Streaming |
| P0 | 验证 Vue 接入方式 | SDK / iframe / WebRTC 原生 |
| P0 | 验证中文支持 | 中文 ASR / TTS / LLM |
| P0 | 验证 transcript 返回 | 是否能拿到用户语音转文字 |
| P0 | 验证是否支持外部 LLM | 是否可以接自己的模型 |
| P0 | 验证延迟 | 首包时间、回答延迟 |
| P0 | 验证计费方式 | 按分钟 / 会话 / 调用次数 |
| P0 | 做最小 Demo | 一个 HTML / Vue 测试页跑通 |
| P1 | 验证打断能力 | 是否支持 interrupt |
| P1 | 验证重连机制 | WebRTC 断线后是否可恢复 |
| P1 | 验证并发限制 | 免费 / 付费额度限制 |

### 2.3 API 选型评分表

| 维度 | 权重 | 说明 |
|---|---:|---|
| 实时对话能力 | 25% | 是否真正低延迟 |
| Vue 接入难度 | 15% | SDK 是否兼容 Vue |
| 中文能力 | 15% | 中文识别、中文语音自然度 |
| transcript 能力 | 15% | 是否能返回用户转写和 AI 回复 |
| API 文档质量 | 10% | 是否清晰、完整 |
| 成本 | 10% | 试用额度和正式价格 |
| 稳定性 | 10% | 连接质量、失败率 |

硬性淘汰条件：

```text
只支持异步生成视频，不支持实时对话，直接淘汰。
```

---

## 3. 前端开发任务

### 3.1 前端目录任务

```text
src/
  api/
  components/
  services/
  stores/
  views/
```

### 3.2 前端 P0 任务

| 编号 | 任务 | 说明 | 验收标准 |
|---|---|---|---|
| FE-P0-1 | 初始化 Vue 3 项目 | Vite + TypeScript | 项目可启动 |
| FE-P0-2 | 创建实时对话页面 | RealtimeAvatarPage | 页面结构完整 |
| FE-P0-3 | 数字人视频组件 | DigitalHumanStage | 能显示数字人视频 |
| FE-P0-4 | 麦克风权限申请 | VoiceInputController | 浏览器能获取麦克风 |
| FE-P0-5 | 开始 / 停止说话按钮 | 控制录音状态 | 状态切换正常 |
| FE-P0-6 | 实时状态栏 | SessionStatusBar | 展示连接中、聆听中、回答中 |
| FE-P0-7 | 用户转写展示 | SpeechToTextPanel | 显示用户语音文字 |
| FE-P0-8 | AI 回复展示 | AITranscriptPanel | 显示数字人回复文本 |
| FE-P0-9 | 调用后端创建 session | POST /api/realtime/sessions | 能拿到连接信息 |
| FE-P0-10 | 接入数字人 SDK / WebRTC | 根据供应商实现 | 可完成一轮语音对话 |
| FE-P0-11 | 会话结束按钮 | DELETE session | 能关闭会话 |
| FE-P0-12 | 基础错误提示 | 麦克风失败 / 连接失败 | 用户能知道失败原因 |

### 3.3 前端 P1 任务

| 编号 | 任务 | 说明 |
|---|---|---|
| FE-P1-1 | 打断按钮 | 中断数字人回答 |
| FE-P1-2 | 断线重连 UI | 显示重连状态 |
| FE-P1-3 | Provider 配置页面 | 配置数字人、模型、声音 |
| FE-P1-4 | 对话历史页面 | 查看历史 messages |
| FE-P1-5 | 音量检测 | 判断用户是否在说话 |
| FE-P1-6 | 浏览器兼容检测 | Chrome 优先 |
| FE-P1-7 | 手动输入兜底 | 语音失败时可文字输入 |

### 3.4 前端页面优先顺序

```text
1. RealtimeAvatarPage
2. DigitalHumanStage
3. VoiceInputController
4. SpeechToTextPanel
5. AITranscriptPanel
6. SessionStatusBar
7. ConfigPage
8. HistoryPage
```

---

## 4. 后端开发任务

### 4.1 后端 P0 任务

| 编号 | 任务 | 说明 | 验收标准 |
|---|---|---|---|
| BE-P0-1 | 初始化 FastAPI 项目 | 基础 API 服务 | `/health` 可访问 |
| BE-P0-2 | 配置管理 | 读取 env / config | 能读取 API Key |
| BE-P0-3 | 创建实时会话接口 | `POST /api/realtime/sessions` | 返回 session 信息 |
| BE-P0-4 | 结束实时会话接口 | `DELETE /api/realtime/sessions/{id}` | 能关闭会话 |
| BE-P0-5 | DigitalHumanAdapter 基类 | 统一数字人接口 | 不直接写死业务逻辑 |
| BE-P0-6 | 实现 1 个数字人 Adapter | 接入选定供应商 | 能创建真实会话 |
| BE-P0-7 | ConversationService | 保存会话和消息 | DB 有记录 |
| BE-P0-8 | 保存用户转写文本接口 | messages 接口 | 能保存 transcript |
| BE-P0-9 | 保存 AI 回复文本接口 | messages 接口 | 能保存 assistant 内容 |
| BE-P0-10 | 错误统一返回 | API 错误格式统一 | 前端可识别 |
| BE-P0-11 | 基础日志 | 记录 API 调用失败 | 能定位失败原因 |

### 4.2 后端 P1 任务

| 编号 | 任务 | 说明 |
|---|---|---|
| BE-P1-1 | Provider 配置接口 | 保存供应商配置 |
| BE-P1-2 | API Key 加密存储 | 不明文入库 |
| BE-P1-3 | Realtime events WebSocket | 推送状态事件 |
| BE-P1-4 | STT WebSocket | 后端接实时语音识别 |
| BE-P1-5 | 打断接口 | `POST /interrupt` |
| BE-P1-6 | 会话超时关闭 | 防止成本失控 |
| BE-P1-7 | 延迟日志 | 记录创建、连接、回答耗时 |
| BE-P1-8 | Mock Adapter | 没有真实 API 时可开发测试 |

### 4.3 后端模块优先顺序

```text
1. main.py / health check
2. settings.py
3. DigitalHumanAdapter base
4. 一个真实 Provider Adapter
5. realtime session API
6. conversation service
7. message API
8. event log
9. config API
10. STT WebSocket
```

---

## 5. 数据库开发任务

### 5.1 P0 数据表

| 表 | 必要性 | 用途 |
|---|---|---|
| conversations | P0 | 会话 |
| messages | P0 | 用户和 AI 文本 |
| realtime_sessions | P0 | 实时数字人会话 |
| event_logs | P0 | 错误和状态日志 |

### 5.2 P1 数据表

| 表 | 必要性 | 用途 |
|---|---|---|
| provider_configs | P1 | 供应商配置 |
| usage_records | P1 | 统计调用量和成本 |
| users | P2 | 用户系统 |
| avatars | P2 | 数字人形象管理 |

### 5.3 数据库任务清单

| 编号 | 任务 | 优先级 | 验收标准 |
|---|---|---|---|
| DB-P0-1 | 设计 conversations 表 | P0 | 可创建会话 |
| DB-P0-2 | 设计 messages 表 | P0 | 可保存对话文本 |
| DB-P0-3 | 设计 realtime_sessions 表 | P0 | 可记录实时会话状态 |
| DB-P0-4 | 设计 event_logs 表 | P0 | 可记录错误日志 |
| DB-P0-5 | SQLAlchemy Models | P0 | ORM 可用 |
| DB-P0-6 | Alembic 迁移 | P0 | 可初始化数据库 |
| DB-P1-1 | provider_configs 表 | P1 | 可保存供应商配置 |
| DB-P1-2 | usage_records 表 | P1 | 可统计用量 |
| DB-P1-3 | API Key 加密字段 | P1 | 不明文保存密钥 |

---

## 6. 测试任务

### 6.1 P0 测试

| 编号 | 测试项 | 验收标准 |
|---|---|---|
| TEST-P0-1 | 麦克风权限测试 | 拒绝 / 允许都有提示 |
| TEST-P0-2 | 创建实时会话测试 | 后端返回 session 信息 |
| TEST-P0-3 | 数字人连接测试 | 前端可显示视频 |
| TEST-P0-4 | 语音输入测试 | 用户说话能被识别 |
| TEST-P0-5 | 数字人回答测试 | 能完成一轮语音问答 |
| TEST-P0-6 | transcript 展示测试 | 用户文字能显示 |
| TEST-P0-7 | AI 回复展示测试 | 回复文字能显示 |
| TEST-P0-8 | 会话结束测试 | 前后端状态一致 |
| TEST-P0-9 | API 失败测试 | 前端有错误提示 |
| TEST-P0-10 | 数据保存测试 | DB 中有 messages |

### 6.2 P1 测试

| 编号 | 测试项 | 说明 |
|---|---|---|
| TEST-P1-1 | 断网重连 | WebRTC 断开后恢复 |
| TEST-P1-2 | 打断测试 | 回答中断是否生效 |
| TEST-P1-3 | 长语音测试 | 超过时长是否截断 |
| TEST-P1-4 | 空闲超时测试 | 不说话是否自动关闭 |
| TEST-P1-5 | 多轮对话测试 | 上下文是否正常 |
| TEST-P1-6 | 并发测试 | 多个会话是否互相影响 |
| TEST-P1-7 | 成本限制测试 | 是否限制时长和次数 |

---

## 7. 部署任务

### 7.1 MVP 部署方式

推荐先用简单部署：

```text
前端：Nginx 静态部署
后端：Docker + Uvicorn
数据库：PostgreSQL 或 SQLite
反向代理：Nginx
HTTPS：必须
```

注意：浏览器麦克风和 WebRTC 通常要求 HTTPS 环境，本地开发可以用 localhost。

### 7.2 部署任务清单

| 编号 | 任务 | 优先级 | 说明 |
|---|---|---|---|
| DEP-P0-1 | 前端 build | P0 | 生成静态文件 |
| DEP-P0-2 | 后端 Dockerfile | P0 | FastAPI 容器化 |
| DEP-P0-3 | 配置环境变量 | P0 | API Key、DB URL |
| DEP-P0-4 | 数据库初始化 | P0 | 建表和迁移 |
| DEP-P0-5 | Nginx 反向代理 | P0 | 转发 API 和前端 |
| DEP-P0-6 | HTTPS 配置 | P0 | 麦克风和 WebRTC 需要 |
| DEP-P0-7 | 健康检查接口 | P0 | `/health` |
| DEP-P1-1 | 日志持久化 | P1 | 容器日志挂载 |
| DEP-P1-2 | 错误监控 | P1 | Sentry 等 |
| DEP-P1-3 | 自动部署脚本 | P1 | 简化发布 |
| DEP-P1-4 | Redis 部署 | P1 | 状态缓存和限流 |

---

## 8. 推荐开发里程碑

### Milestone 1：第三方 API 可用性验证

目标：

```text
证明选定数字人 API 能在 Vue 中完成实时语音对话。
```

任务：

```text
API 调研
获取测试 Key
Vue Demo 页面
接入数字人 SDK / WebRTC
完成一轮语音对话
确认 transcript 来源
```

验收：

```text
用户说一句话，数字人能语音回答，前端能看到画面。
```

这是最关键的里程碑。如果这一步失败，不要继续做数据库和后台。

### Milestone 2：FastAPI 会话中控

目标：

```text
把 API Key 从前端移到后端。
```

任务：

```text
FastAPI 项目初始化
创建实时 session 接口
实现 DigitalHumanAdapter
前端通过后端获取临时连接信息
结束会话接口
基础错误处理
```

验收：

```text
前端不保存真实 API Key，也能创建数字人会话。
```

### Milestone 3：前端完整 MVP 页面

目标：

```text
形成可演示的产品界面。
```

任务：

```text
数字人视频区
语音控制区
用户转写展示
AI 回复展示
状态栏
错误提示
结束会话
```

验收：

```text
非开发人员能打开页面完成一次实时语音对话。
```

### Milestone 4：数据保存与日志

目标：

```text
会话可追踪，问题可排查。
```

任务：

```text
conversations 表
messages 表
realtime_sessions 表
event_logs 表
保存用户 transcript
保存 AI 回复
保存错误日志
```

验收：

```text
完成一次对话后，数据库中能查到会话和消息。
```

### Milestone 5：MVP 部署

目标：

```text
部署到一台服务器，可外部访问演示。
```

任务：

```text
前端 build
后端 Docker
数据库初始化
Nginx 代理
HTTPS
环境变量配置
健康检查
```

验收：

```text
通过公网 HTTPS 地址访问，能完成实时语音数字人对话。
```

---

## 9. 推荐开发顺序总表

### 第一优先级：先做

```text
1. 第三方实时数字人 API 调研
2. Vue 最小 Demo 接入数字人
3. 验证语音输入和数字人实时回答
4. 验证 transcript 获取方式
5. FastAPI 创建 session 接口
6. 前端通过后端拿临时连接信息
```

### 第二优先级：再做

```text
7. 实时对话页面组件化
8. 状态栏
9. 用户语音转文字展示
10. AI 回复文字展示
11. 会话结束
12. 错误提示
13. 保存 conversations / messages
```

### 第三优先级：最后做

```text
14. Provider 配置页
15. 对话历史页
16. event_logs
17. 打断
18. 重连
19. 后端 STT
20. 部署优化
```

---

## 10. MVP 最小任务包

如果时间非常紧，只做这个任务包：

```text
1. 选定一个实时数字人 API
2. Vue 页面接入数字人实时视频
3. 用户能说话
4. 数字人能回答
5. 前端显示用户转写文字
6. FastAPI 创建 session
7. 后端保存 API Key
8. 保存一轮对话记录
9. 部署到 HTTPS 环境
```

这就是能演示、能交差、还能继续扩展的最小版本。

---

## 11. 不要优先做的事

这些看起来像“软件功能”，但会拖慢 MVP：

```text
登录注册
权限系统
多用户
支付
复杂后台
多供应商完整兼容
知识库
报表
用量分析
自研语音识别
自研数字人渲染
复杂 UI 动画
```

现在的主战场只有一个：

```text
实时语音数字人对话能不能稳定跑通。
```
