# 即梦数字人后端

这是数字人 MVP 的 FastAPI 后端。它保留了本地 `mock` 供应商，并新增即梦 AI 供应商，由服务端负责对火山引擎 Visual OpenAPI 请求进行签名。

## 运行

```powershell
copy .env.example .env
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 主要接口

- `POST /api/v1/realtime/sessions`
- `GET /api/v1/realtime/sessions/{session_id}`
- `GET /api/v1/realtime/sessions/{session_id}?sync_provider=true`
- `POST /api/v1/realtime/sessions/{session_id}/speak`
- `GET /api/v1/realtime/sessions/{session_id}/drives/{drive_id}`
- `DELETE /api/v1/realtime/sessions/{session_id}`

## 即梦供应商

```env
DIGITAL_HUMAN_PROVIDER=jimeng
JIMENG_ACCESS_KEY=
JIMENG_SECRET_KEY=
JIMENG_API_ENDPOINT=https://visual.volcengineapi.com/
JIMENG_REGION=cn-north-1
JIMENG_SERVICE=cv
JIMENG_API_VERSION=2022-08-31
JIMENG_SUBMIT_ACTION=CVSubmitTask
JIMENG_QUERY_ACTION=CVGetResult
JIMENG_CREATE_ROLE_REQ_KEY=jimeng_realman_avatar_picture_create_role_omni
JIMENG_VIDEO_REQ_KEY=jimeng_realman_avatar_picture_omni_v2
JIMENG_DEFAULT_IMAGE_URL=
JIMENG_DEFAULT_AUDIO_URL=
```

`create_session` 会提交主体识别任务，并返回包含即梦角色任务信息的 SDK 风格连接 payload。`speak` 会提交视频生成任务并返回 `drive_id`；随后前端会轮询驱动状态接口，直到视频 URL 可用。

如需使用账号专属请求体，请通过以下 JSON 覆盖字段配置：

- `JIMENG_CREATE_ROLE_PAYLOAD_JSON`
- `JIMENG_VIDEO_PAYLOAD_JSON`
- `JIMENG_QUERY_PAYLOAD_JSON`

视频 payload 模板支持 `{text}`、`{role_task_id}`、`{task_id}`、`{audio_url}`、`{req_key}` 和 `{return_url}`。
