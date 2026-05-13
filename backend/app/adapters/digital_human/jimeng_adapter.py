from __future__ import annotations

import copy
import json
from typing import Any, Optional

from app.adapters.digital_human.base import (
    DigitalHumanAdapter,
    ProviderDriveResult,
    ProviderDriveStatus,
    ProviderSession,
    ProviderSessionStatus,
)
from app.core.errors import ApiException
from app.core.settings import settings
from app.core.time import utc_after_iso
from app.schemas.api_contract import DigitalHumanConnection, SdkConnection
from app.services.jimeng.client import JimengApiClient


def _json_dict(raw: str, env_name: str) -> dict[str, Any]:
    if not raw.strip():
        return {}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ApiException(
            code="PROVIDER_NOT_CONFIGURED",
            message=f"{env_name} is not valid JSON.",
            status_code=400,
        ) from exc
    if not isinstance(value, dict):
        raise ApiException(
            code="PROVIDER_NOT_CONFIGURED",
            message=f"{env_name} must be a JSON object.",
            status_code=400,
        )
    return value


def _merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        current = merged.get(key)
        if isinstance(current, dict) and isinstance(value, dict):
            merged[key] = _merge_dict(current, value)
        else:
            merged[key] = value
    return merged


def _render_templates(value: Any, context: dict[str, Any]) -> Any:
    if isinstance(value, str):
        try:
            return value.format(**context)
        except (KeyError, ValueError):
            return value
    if isinstance(value, list):
        return [_render_templates(item, context) for item in value]
    if isinstance(value, dict):
        return {key: _render_templates(item, context) for key, item in value.items()}
    return value


def _pick(data: dict[str, Any], *keys: str) -> Any:
    lowered = {key.lower(): value for key, value in data.items()}
    for key in keys:
        if key in data and data[key] not in (None, ""):
            return data[key]
        value = lowered.get(key.lower())
        if value not in (None, ""):
            return value
    return None


def _get_case_insensitive(data: dict[str, Any], key: str) -> Any:
    lowered = key.lower()
    for item_key, value in data.items():
        if item_key.lower() == lowered:
            return value
    return None


def _pick_path(data: dict[str, Any], *paths: str) -> Any:
    for path in paths:
        current: Any = data
        for part in path.split("."):
            if not isinstance(current, dict):
                current = None
                break
            current = _get_case_insensitive(current, part)
        if current not in (None, ""):
            return current
    return None


def _as_text(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def _as_url(value: Any) -> str | None:
    text = _as_text(value)
    if not text:
        return None
    if text.startswith("http://") or text.startswith("https://"):
        return text
    return None


def _as_url_list(value: Any) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        return [value] if _as_url(value) else []
    if isinstance(value, list):
        return [item for item in (_as_url(entry) for entry in value) if item]
    return []


def _task_id(data: dict[str, Any]) -> str | None:
    value = (
        _pick(data, "task_id", "TaskId", "taskId", "id")
        or _pick_path(data, "task.task_id", "Task.TaskId", "result.task_id", "Result.TaskId")
    )
    return _as_text(value)


def _collect_video_urls(value: Any) -> list[str]:
    urls: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            key_lower = key.lower()
            if "url" in key_lower and ("video" in key_lower or key_lower in {"url", "result_url", "play_url"}):
                urls.extend(_as_url_list(item))
            urls.extend(_collect_video_urls(item))
    elif isinstance(value, list):
        for item in value:
            urls.extend(_collect_video_urls(item))
    elif isinstance(value, str):
        url = _as_url(value)
        if url:
            urls.append(url)
    seen: set[str] = set()
    unique_urls: list[str] = []
    for url in urls:
        if url not in seen:
            seen.add(url)
            unique_urls.append(url)
    return unique_urls


def _raw_status(data: dict[str, Any]) -> Any:
    value = _pick(data, "status", "Status", "task_status", "TaskStatus", "state", "State")
    if value not in (None, ""):
        return value
    return _pick_path(data, "task.status", "result.status", "Result.Status")


def _map_session_status(raw_status: Any, *, has_video: bool = False) -> str:
    if has_video:
        return "connected"
    if raw_status is None:
        return "connecting"
    normalized = str(raw_status).strip().lower()
    if normalized in {"done", "success", "succeeded", "finished", "completed", "3", "4"}:
        return "connected"
    if normalized in {"failed", "fail", "error", "canceled", "cancelled", "2", "-1"}:
        return "failed"
    return "connecting"


def _map_drive_status(raw_status: Any, *, has_video: bool = False) -> str:
    if has_video:
        return "completed"
    if raw_status is None:
        return "processing"
    normalized = str(raw_status).strip().lower()
    if normalized in {"done", "success", "succeeded", "finished", "completed", "3", "4"}:
        return "completed"
    if normalized in {"failed", "fail", "error", "canceled", "cancelled", "2", "-1"}:
        return "failed"
    return "processing"


def _fail_reason(data: dict[str, Any]) -> str | None:
    return _as_text(
        _pick(data, "message", "Message", "fail_reason", "FailReason", "error_message", "ErrorMessage")
        or _pick_path(data, "error.message", "Error.Message", "ResponseMetadata.Error.Message")
    )


class JimengDigitalHumanAdapter(DigitalHumanAdapter):
    provider = "jimeng"

    def _ensure_configured(self) -> None:
        if not settings.jimeng_access_key or not settings.jimeng_secret_key:
            raise ApiException(
                code="PROVIDER_NOT_CONFIGURED",
                message="Jimeng AccessKey or SecretKey is missing.",
                status_code=400,
                details={
                    "provider": self.provider,
                    "required_env": ["JIMENG_ACCESS_KEY", "JIMENG_SECRET_KEY"],
                },
            )

    def _client(self) -> JimengApiClient:
        self._ensure_configured()
        return JimengApiClient(
            endpoint=settings.jimeng_endpoint,
            access_key=settings.jimeng_access_key,
            secret_key=settings.jimeng_secret_key,
            region=settings.jimeng_region,
            service=settings.jimeng_service,
            version=settings.jimeng_api_version,
            timeout_seconds=settings.digital_human_request_timeout_seconds,
        )

    async def _call_action(
        self,
        action: str,
        body: dict[str, Any],
        failure_code: str,
    ) -> dict[str, Any]:
        try:
            return await self._client().post_action(action, body, failure_code=failure_code)
        except ApiException as exc:
            if isinstance(exc.details, dict):
                exc.details.setdefault("provider", self.provider)
            raise

    def _image_url(self, avatar_id: str, metadata: dict[str, Any]) -> str | None:
        return (
            _as_url(metadata.get("image_url"))
            or _as_url(metadata.get("avatar_image_url"))
            or next(iter(_as_url_list(metadata.get("image_urls"))), None)
            or _as_url(settings.jimeng_default_image_url)
            or _as_url(avatar_id)
        )

    def _create_role_body(self, image_url: str, metadata: dict[str, Any]) -> dict[str, Any]:
        base: dict[str, Any] = {
            "req_key": settings.jimeng_create_role_req_key,
            "image_urls": [image_url],
            "return_url": settings.jimeng_default_return_url,
        }
        body = _merge_dict(base, _json_dict(settings.jimeng_create_role_payload_json, "JIMENG_CREATE_ROLE_PAYLOAD_JSON"))
        override = metadata.get("jimeng_create_role_payload") or metadata.get("jimeng_create_payload")
        if isinstance(override, dict):
            body = _merge_dict(body, override)
        return body

    def _video_body(
        self,
        *,
        role_task_id: str,
        text: str,
        voice_id: str | None,
    ) -> dict[str, Any]:
        audio_url = _as_url(voice_id) or _as_url(settings.jimeng_default_audio_url)
        context = {
            "role_task_id": role_task_id,
            "task_id": role_task_id,
            "text": text,
            "audio_url": audio_url or "",
            "req_key": settings.jimeng_video_req_key,
            "return_url": settings.jimeng_default_return_url,
        }
        configured = _json_dict(settings.jimeng_video_payload_json, "JIMENG_VIDEO_PAYLOAD_JSON")
        if configured:
            return _render_templates(configured, context)

        body: dict[str, Any] = {
            "req_key": settings.jimeng_video_req_key,
            "role_task_id": role_task_id,
            "text": text,
            "return_url": settings.jimeng_default_return_url,
        }
        if audio_url:
            body["audio_url"] = audio_url
        return body

    def _query_body(self, *, req_key: str, task_id: str) -> dict[str, Any]:
        context = {"req_key": req_key, "task_id": task_id}
        configured = _json_dict(settings.jimeng_query_payload_json, "JIMENG_QUERY_PAYLOAD_JSON")
        if configured:
            return _render_templates(configured, context)
        return {"req_key": req_key, "task_id": task_id}

    async def create_session(
        self,
        avatar_id: str,
        voice_id: Optional[str],
        language: str,
        llm_provider: str,
        metadata: Optional[dict] = None,
    ) -> ProviderSession:
        metadata = metadata or {}
        image_url = self._image_url(avatar_id, metadata)
        if not image_url:
            raise ApiException(
                code="PROVIDER_NOT_CONFIGURED",
                message="Jimeng requires an avatar image URL. Set JIMENG_DEFAULT_IMAGE_URL or pass metadata.image_url.",
                status_code=400,
                details={"provider": self.provider},
            )

        data = await self._call_action(
            settings.jimeng_submit_action,
            self._create_role_body(image_url, metadata),
            failure_code="PROVIDER_SESSION_CREATE_FAILED",
        )
        provider_session_id = _task_id(data)
        if not provider_session_id:
            raise ApiException(
                code="PROVIDER_SESSION_CREATE_FAILED",
                message="Jimeng role creation response does not include task_id.",
                status_code=502,
                details={"provider": self.provider, "data_keys": sorted(data.keys())},
            )

        connection = DigitalHumanConnection(
            mode="sdk",
            client_token=provider_session_id,
            expires_at=utc_after_iso(settings.session_max_seconds),
            sdk=SdkConnection(
                vendor=self.provider,
                init_payload={
                    "role_task_id": provider_session_id,
                    "image_url": image_url,
                    "submit_action": settings.jimeng_submit_action,
                    "query_action": settings.jimeng_query_action,
                    "create_role_req_key": settings.jimeng_create_role_req_key,
                    "video_req_key": settings.jimeng_video_req_key,
                    "poll_interval_seconds": settings.jimeng_drive_poll_interval_seconds,
                    "poll_attempts": settings.jimeng_drive_poll_attempts,
                    "raw": data,
                },
            ),
            webrtc=None,
            iframe=None,
        )
        return ProviderSession(
            provider_session_id=provider_session_id,
            status="connecting",
            connection=connection,
        )

    async def close_session(self, provider_session_id: str) -> None:
        return None

    async def interrupt(self, provider_session_id: str, reason: str) -> None:
        raise NotImplementedError

    async def get_session_status(self, provider_session_id: str) -> ProviderSessionStatus:
        data = await self._call_action(
            settings.jimeng_query_action,
            self._query_body(req_key=settings.jimeng_create_role_req_key, task_id=provider_session_id),
            failure_code="PROVIDER_STATUS_QUERY_FAILED",
        )
        raw = _raw_status(data)
        return ProviderSessionStatus(
            provider_session_id=provider_session_id,
            status=_map_session_status(raw),
            raw_status=raw,
            fail_reason=_fail_reason(data),
        )

    async def speak_text(
        self,
        provider_session_id: str,
        text: str,
        voice_id: Optional[str] = None,
        interrupt: bool = True,
        speech_rate: Optional[int] = None,
        pitch_rate: Optional[int] = None,
        volume: Optional[int] = None,
    ) -> ProviderDriveResult:
        trimmed = text.strip()
        if not trimmed:
            raise ApiException(
                code="VALIDATION_ERROR",
                message="Speak text must not be empty.",
                status_code=400,
            )
        if len(trimmed) > settings.max_assistant_reply_chars:
            trimmed = trimmed[: settings.max_assistant_reply_chars]

        data = await self._call_action(
            settings.jimeng_submit_action,
            self._video_body(role_task_id=provider_session_id, text=trimmed, voice_id=voice_id),
            failure_code="PROVIDER_DRIVE_TEXT_FAILED",
        )
        drive_id = _task_id(data)
        if not drive_id:
            raise ApiException(
                code="PROVIDER_DRIVE_TEXT_FAILED",
                message="Jimeng video generation response does not include task_id.",
                status_code=502,
                details={"provider": self.provider, "data_keys": sorted(data.keys())},
            )
        urls = _collect_video_urls(data)
        return ProviderDriveResult(
            drive_id=drive_id,
            status=_map_drive_status(_raw_status(data), has_video=bool(urls)),
            payload={
                "provider": self.provider,
                "task_id": drive_id,
                "video_url": urls[0] if urls else None,
                "video_urls": urls,
                "poll_interval_seconds": settings.jimeng_drive_poll_interval_seconds,
                "poll_attempts": settings.jimeng_drive_poll_attempts,
                "raw": data,
            },
        )

    async def get_drive_status(self, provider_session_id: str, drive_id: str) -> ProviderDriveStatus:
        data = await self._call_action(
            settings.jimeng_query_action,
            self._query_body(req_key=settings.jimeng_video_req_key, task_id=drive_id),
            failure_code="PROVIDER_DRIVE_STATUS_QUERY_FAILED",
        )
        urls = _collect_video_urls(data)
        raw = _raw_status(data)
        return ProviderDriveStatus(
            drive_id=drive_id,
            status=_map_drive_status(raw, has_video=bool(urls)),
            video_url=urls[0] if urls else None,
            video_urls=urls,
            raw_status=raw,
            fail_reason=_fail_reason(data),
            payload={"provider": self.provider, "raw": data},
        )
