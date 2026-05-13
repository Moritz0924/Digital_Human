# 即梦数字人 MVP

这个工作区包含一个 FastAPI 后端和一个 Vue 演示界面，用于实现 AI 数字人流程。真实供应商通路目前接入火山引擎 Visual OpenAPI 上的即梦 AI，同时保留 `mock` 模式用于本地开发。

## 后端

```powershell
cd backend
copy .env.example .env
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

OpenAPI 文档：

```text
http://localhost:8000/docs
```

即梦模式使用官方的两步数字人流程：

- `CVSubmitTask` + `jimeng_realman_avatar_picture_create_role_omni` 用于数字人主体识别。
- `CVSubmitTask` + `jimeng_realman_avatar_picture_omni_v2` 用于视频生成。
- `CVGetResult` 用于轮询角色/视频任务状态。

使用真实供应商前，请先设置这些仅后端使用的配置：

```env
DIGITAL_HUMAN_PROVIDER=jimeng
JIMENG_ACCESS_KEY=
JIMENG_SECRET_KEY=
JIMENG_DEFAULT_IMAGE_URL=https://...
```

如果官方请求体发生变化，或你的账号使用了定制化结构，可以通过 `JIMENG_CREATE_ROLE_PAYLOAD_JSON`、`JIMENG_VIDEO_PAYLOAD_JSON` 和 `JIMENG_QUERY_PAYLOAD_JSON` 覆盖默认 payload。这些 JSON 字段支持 `{text}`、`{role_task_id}`、`{task_id}`、`{audio_url}` 等模板值。

## 前端

```powershell
cd digital_human_vue_frontend_mock_api\digital_human_vue_frontend_mock_api
npm install
npm run dev
```

前端运行在 `http://localhost:5173`，并会把 `/api` 代理到 `http://127.0.0.1:8000` 上的 FastAPI 后端。

即梦模式需要设置：

```env
VITE_DEFAULT_PROVIDER=jimeng
VITE_DEFAULT_AVATAR_ID=https://...
VITE_JIMENG_AVATAR_IMAGE_URL=https://...
```

当前界面会为每条助手回复提交一次即梦视频生成任务，轮询后端的驱动状态接口，并在生成完成后于舞台区域播放返回的视频 URL。
