from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.core.errors import success_response
from app.db.session import get_db
from app.schemas.api_contract import ClientEventLogRequest
from app.services.event_log_service import EventLogService


router = APIRouter(prefix="/logs", tags=["logs"])


@router.post("/client-events")
def save_client_event(payload: ClientEventLogRequest, request: Request, db=Depends(get_db)):
    data = EventLogService(db).save_client_event(payload)
    return success_response(request, data)

