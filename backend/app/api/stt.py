from __future__ import annotations

from fastapi import APIRouter, File, Form, Request, UploadFile, WebSocket

from app.core.errors import ApiException, success_response
from app.core.settings import settings
from app.core.time import utc_now_iso
from app.schemas.api_contract import STTRecognizeResponse
from app.services.stt.factory import get_stt_client


router = APIRouter(prefix="/stt", tags=["stt"])


@router.post("/recognize")
async def recognize_speech(
    request: Request,
    file: UploadFile = File(...),
    language: str = Form("zh-CN"),
):
    audio_bytes = await file.read()
    if not audio_bytes:
        raise ApiException(
            code="VALIDATION_ERROR",
            message="Audio file must not be empty.",
            status_code=400,
        )

    max_bytes = max(1, settings.stt_max_record_seconds) * 1024 * 1024
    if len(audio_bytes) > max_bytes:
        raise ApiException(
            code="VALIDATION_ERROR",
            message="Audio file exceeds the configured demo limit.",
            status_code=400,
            details={"max_bytes": max_bytes},
        )

    stt_client = get_stt_client()
    result = await stt_client.recognize(audio_bytes, language=language)
    data = STTRecognizeResponse(
        text=result.text,
        confidence=result.confidence,
        duration_ms=result.duration_ms,
        provider=result.provider,
        language=language,
    )
    return success_response(request, data)


@router.websocket("/stream")
async def stt_stream(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json(
        {
            "type": "error",
            "code": "NOT_IMPLEMENTED",
            "message": "Backend STT WebSocket is reserved for P1.",
            "timestamp": utc_now_iso(),
        }
    )
    await websocket.close(code=1000)
