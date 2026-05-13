from __future__ import annotations

from fastapi import APIRouter, Request

from app.core.errors import ApiException, success_response
from app.core.settings import settings
from app.core.time import utc_now_iso
from app.schemas.api_contract import (
    DigitalHumanProviderConfig,
    LlmProviderConfig,
    ProviderConfigResponse,
    SaveProviderConfigRequest,
    SaveProviderConfigResponse,
    SttProviderConfig,
)


router = APIRouter(prefix="/config", tags=["config"])


@router.get("/providers")
def get_providers(request: Request):
    configured_provider = settings.digital_human_provider.strip().lower()
    digital_human = [
        DigitalHumanProviderConfig(
            provider="mock",
            enabled=True,
            connection_modes=["iframe"],
            default_avatar_id=settings.default_avatar_id,
            default_voice_id=settings.default_voice_id,
            supports_transcript=True,
            supports_interrupt=True,
            supports_chinese=True,
        )
    ]
    if configured_provider in {"jimeng", "jimengai", "dreamina", "volcengine"}:
        digital_human.append(
            DigitalHumanProviderConfig(
                provider="jimeng",
                enabled=bool(settings.jimeng_access_key and settings.jimeng_secret_key),
                connection_modes=["sdk"],
                default_avatar_id=settings.default_avatar_id,
                default_voice_id=settings.default_voice_id,
                supports_transcript=False,
                supports_interrupt=False,
                supports_chinese=True,
            )
        )
    elif configured_provider != "mock":
        digital_human.append(
            DigitalHumanProviderConfig(
                provider=settings.digital_human_provider,
                enabled=bool(settings.digital_human_api_key),
                connection_modes=["sdk", "webrtc"],
                default_avatar_id=settings.default_avatar_id,
                default_voice_id=settings.default_voice_id,
                supports_transcript=False,
                supports_interrupt=False,
                supports_chinese=True,
            )
        )

    data = ProviderConfigResponse(
        digital_human=digital_human,
        llm=[
            LlmProviderConfig(
                provider=settings.llm_provider,
                enabled=True,
                default_model=settings.llm_model or None,
            )
        ],
        stt=[
            SttProviderConfig(provider="provider", enabled=True),
            SttProviderConfig(provider="browser", enabled=True),
            SttProviderConfig(provider="backend", enabled=True),
        ],
    )
    return success_response(request, data)


@router.post("/providers")
def save_provider_config(payload: SaveProviderConfigRequest, request: Request):
    raise ApiException(
        code="NOT_IMPLEMENTED",
        message="Provider config persistence is reserved for P1 and is not enabled in MVP.",
        status_code=501,
        details={
            "provider_type": payload.provider_type,
            "provider": payload.provider,
            "updated_at": utc_now_iso(),
            "response_shape": SaveProviderConfigResponse(
                provider_type=payload.provider_type,
                provider=payload.provider,
                enabled=payload.enabled,
                updated_at=utc_now_iso(),
            ).model_dump(mode="json"),
        },
    )
