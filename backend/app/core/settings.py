from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default)


def _env_int(name: str, default: int) -> int:
    value = _env(name, str(default))
    try:
        return int(value)
    except ValueError:
        return default


def _env_bool(name: str, default: bool = False) -> bool:
    value = _env(name, "true" if default else "false").strip().lower()
    return value in {"1", "true", "yes", "on"}


def _env_list(name: str, default: str = "") -> list[str]:
    raw = _env(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def resolve_sqlite_path(database_url: str) -> Path:
    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        raise ValueError("Only sqlite:/// DATABASE_URL values are supported by this MVP backend.")

    raw_path = database_url[len(prefix) :]
    path = Path(raw_path)
    if not path.is_absolute():
        path = BACKEND_DIR / path
    return path.resolve()


@dataclass(frozen=True)
class Settings:
    app_name: str = _env("APP_NAME", "realtime-avatar-backend")
    app_env: str = _env("APP_ENV", "development")
    app_version: str = _env("APP_VERSION", "1.0.0")
    backend_host: str = _env("BACKEND_HOST", "0.0.0.0")
    backend_port: int = _env_int("BACKEND_PORT", 8000)
    api_prefix: str = _env("API_PREFIX", "/api/v1")
    database_url: str = _env("DATABASE_URL", "sqlite:///./data/dev.db")
    cors_origins: list[str] = None  # type: ignore[assignment]
    digital_human_provider: str = _env("DIGITAL_HUMAN_PROVIDER", "mock")
    digital_human_api_key: str = _env("DIGITAL_HUMAN_API_KEY", "")
    digital_human_base_url: str = _env("DIGITAL_HUMAN_BASE_URL", "")
    digital_human_request_timeout_seconds: int = _env_int("DIGITAL_HUMAN_REQUEST_TIMEOUT_SECONDS", 15)
    default_avatar_id: str = _env("DEFAULT_AVATAR_ID", "mock_avatar")
    default_voice_id: str = _env("DEFAULT_VOICE_ID", "mock_voice")
    jimeng_access_key: str = _env("JIMENG_ACCESS_KEY", _env("VOLC_ACCESS_KEY", ""))
    jimeng_secret_key: str = _env(
        "JIMENG_SECRET_KEY",
        _env("VOLC_SECRET_KEY", _env("DIGITAL_HUMAN_API_KEY", "")),
    )
    jimeng_endpoint: str = _env(
        "JIMENG_API_ENDPOINT",
        _env("DIGITAL_HUMAN_BASE_URL", "https://visual.volcengineapi.com/"),
    )
    jimeng_region: str = _env("JIMENG_REGION", "cn-north-1")
    jimeng_service: str = _env("JIMENG_SERVICE", "cv")
    jimeng_api_version: str = _env("JIMENG_API_VERSION", "2022-08-31")
    jimeng_submit_action: str = _env("JIMENG_SUBMIT_ACTION", "CVSubmitTask")
    jimeng_query_action: str = _env("JIMENG_QUERY_ACTION", "CVGetResult")
    jimeng_create_role_req_key: str = _env(
        "JIMENG_CREATE_ROLE_REQ_KEY",
        "jimeng_realman_avatar_picture_create_role_omni",
    )
    jimeng_video_req_key: str = _env("JIMENG_VIDEO_REQ_KEY", "jimeng_realman_avatar_picture_omni_v2")
    jimeng_default_image_url: str = _env("JIMENG_DEFAULT_IMAGE_URL", "")
    jimeng_default_audio_url: str = _env("JIMENG_DEFAULT_AUDIO_URL", "")
    jimeng_create_role_payload_json: str = _env("JIMENG_CREATE_ROLE_PAYLOAD_JSON", "")
    jimeng_video_payload_json: str = _env("JIMENG_VIDEO_PAYLOAD_JSON", "")
    jimeng_query_payload_json: str = _env("JIMENG_QUERY_PAYLOAD_JSON", "")
    jimeng_default_return_url: bool = _env_bool("JIMENG_DEFAULT_RETURN_URL", True)
    jimeng_drive_poll_interval_seconds: int = _env_int("JIMENG_DRIVE_POLL_INTERVAL_SECONDS", 3)
    jimeng_drive_poll_attempts: int = _env_int("JIMENG_DRIVE_POLL_ATTEMPTS", 20)
    llm_provider: str = _env("LLM_PROVIDER", "provider_builtin")
    llm_model: str = _env("LLM_MODEL", "")
    stt_mode: str = _env("STT_MODE", "backend")
    stt_provider: str = _env("STT_PROVIDER", "mock")
    stt_language: str = _env("STT_LANGUAGE", "zh-CN")
    stt_max_record_seconds: int = _env_int("STT_MAX_RECORD_SECONDS", 5)
    mock_stt_text: str = _env("MOCK_STT_TEXT", "数字人技术的发展趋势是什么？")
    session_max_seconds: int = _env_int("SESSION_MAX_SECONDS", 300)
    session_idle_timeout_seconds: int = _env_int("SESSION_IDLE_TIMEOUT_SECONDS", 60)
    max_user_speech_seconds: int = _env_int("MAX_USER_SPEECH_SECONDS", 30)
    max_assistant_reply_chars: int = _env_int("MAX_ASSISTANT_REPLY_CHARS", 800)
    log_level: str = _env("LOG_LEVEL", "INFO")
    mock_force_create_session_failed: bool = _env_bool("MOCK_FORCE_CREATE_SESSION_FAILED", False)
    mock_force_connection_failed: bool = _env_bool("MOCK_FORCE_CONNECTION_FAILED", False)
    mock_force_message_save_failed: bool = _env_bool("MOCK_FORCE_MESSAGE_SAVE_FAILED", False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "cors_origins",
            _env_list(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
            ),
        )

    @property
    def sqlite_path(self) -> Path:
        return resolve_sqlite_path(self.database_url)

    @property
    def production(self) -> bool:
        return self.app_env.lower() == "production"


settings = Settings()
