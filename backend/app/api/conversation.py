from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Request

from app.core.errors import success_response
from app.db.session import get_db
from app.schemas.api_contract import SaveMessageRequest
from app.services.conversation_service import ConversationService


router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("/{conversation_id}/messages")
def save_message(
    conversation_id: str,
    payload: SaveMessageRequest,
    request: Request,
    db=Depends(get_db),
):
    data = ConversationService(db).save_message(conversation_id, payload)
    return success_response(request, data)


@router.get("/{conversation_id}")
def get_conversation(
    conversation_id: str,
    request: Request,
    limit: int = Query(50, ge=1, le=100),
    before: Optional[str] = None,
    db=Depends(get_db),
):
    data = ConversationService(db).get_detail(conversation_id, limit=limit, before=before)
    return success_response(request, data)


@router.get("")
def list_conversations(
    request: Request,
    limit: int = Query(20, ge=1, le=100),
    cursor: Optional[str] = None,
    db=Depends(get_db),
):
    data = ConversationService(db).list_conversations(limit=limit, cursor=cursor)
    return success_response(request, data)
