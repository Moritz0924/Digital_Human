from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, WebSocket, WebSocketDisconnect

from app.core.errors import ApiException, error_response, success_response
from app.core.time import utc_now_iso
from app.db.session import get_db
from app.schemas.api_contract import (
    CreateRealtimeSessionRequest,
    InterruptRealtimeSessionRequest,
    SpeakRealtimeSessionRequest,
)
from app.services.realtime_session_service import RealtimeSessionService


router = APIRouter(prefix="/realtime/sessions", tags=["realtime"])


@router.post("")
async def create_realtime_session(
    payload: CreateRealtimeSessionRequest,
    request: Request,
    db=Depends(get_db),
):
    data = await RealtimeSessionService(db).create_session(payload)
    return success_response(request, data)


@router.get("/{session_id}")
async def get_realtime_session(
    session_id: str,
    request: Request,
    sync_provider: bool = Query(False),
    db=Depends(get_db),
):
    service = RealtimeSessionService(db)
    if sync_provider:
        data = await service.get_session_with_provider_status(session_id)
    else:
        data = service.get_session(session_id)
    return success_response(request, data)


@router.delete("/{session_id}")
async def close_realtime_session(session_id: str, request: Request, db=Depends(get_db)):
    data = await RealtimeSessionService(db).close_session(session_id)
    return success_response(request, data)


@router.post("/{session_id}/interrupt")
async def interrupt_realtime_session(
    session_id: str,
    payload: InterruptRealtimeSessionRequest,
    request: Request,
    db=Depends(get_db),
):
    data = await RealtimeSessionService(db).interrupt_session(session_id, payload.reason)
    return success_response(request, data)


@router.post("/{session_id}/speak")
async def speak_realtime_session(
    session_id: str,
    payload: SpeakRealtimeSessionRequest,
    request: Request,
    db=Depends(get_db),
):
    data = await RealtimeSessionService(db).speak_session(session_id, payload)
    return success_response(request, data)


@router.get("/{session_id}/drives/{drive_id}")
async def get_realtime_drive_status(
    session_id: str,
    drive_id: str,
    request: Request,
    db=Depends(get_db),
):
    data = await RealtimeSessionService(db).get_drive_status(session_id, drive_id)
    return success_response(request, data)


@router.websocket("/{session_id}/events")
async def realtime_events(session_id: str, websocket: WebSocket):
    await websocket.accept()
    db_generator = get_db()
    db = next(db_generator)
    try:
        session = RealtimeSessionService(db).get_session(session_id)
        await websocket.send_json(
            {
                "event_id": f"evt_{session_id}",
                "type": "session.status_changed",
                "session_id": session.session_id,
                "conversation_id": session.conversation_id,
                "timestamp": utc_now_iso(),
                "payload": {"from": session.status, "to": session.status},
            }
        )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        return
    except ApiException as exc:
        await websocket.send_json(
            {
                "event_id": f"evt_error_{session_id}",
                "type": "error",
                "session_id": session_id,
                "conversation_id": "",
                "timestamp": utc_now_iso(),
                "payload": {"code": exc.code, "message": exc.message, "details": exc.details},
            }
        )
        await websocket.close(code=1008)
    finally:
        try:
            next(db_generator)
        except StopIteration:
            pass
