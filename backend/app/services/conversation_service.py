from __future__ import annotations

import json
import sqlite3
from uuid import uuid4
from typing import Optional

from app.core.errors import ApiException
from app.core.settings import settings
from app.core.time import utc_now_iso
from app.schemas.api_contract import (
    ConversationDetail,
    ConversationListItem,
    ConversationListResponse,
    ConversationMessage,
    SaveMessageRequest,
    SaveMessageResponse,
)
from app.services.event_log_service import EventLogService


DEFAULT_CONVERSATION_TITLE = "Realtime avatar conversation"


def _json_dump(value: Optional[dict]) -> Optional[str]:
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False, default=str)


class ConversationService:
    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        self.event_logs = EventLogService(db)

    def create_conversation(self, title: str = DEFAULT_CONVERSATION_TITLE) -> str:
        conversation_id = str(uuid4())
        now = utc_now_iso()
        self.db.execute(
            """
            INSERT INTO conversations (id, title, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (conversation_id, title, "active", now, now),
        )
        self.db.commit()
        return conversation_id

    def ensure_conversation(self, conversation_id: str) -> sqlite3.Row:
        row = self.db.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        if row is None:
            raise ApiException(
                code="CONVERSATION_NOT_FOUND",
                message="Conversation was not found.",
                status_code=404,
                details={"conversation_id": conversation_id},
            )
        return row

    def save_message(self, conversation_id: str, request: SaveMessageRequest) -> SaveMessageResponse:
        if settings.mock_force_message_save_failed:
            raise ApiException(
                code="MESSAGE_SAVE_FAILED",
                message="Mock backend was configured to fail message saving.",
                status_code=500,
                details={"conversation_id": conversation_id},
            )

        self.ensure_conversation(conversation_id)
        session_row = self.db.execute(
            "SELECT * FROM realtime_sessions WHERE id = ?",
            (request.session_id,),
        ).fetchone()
        if session_row is None:
            raise ApiException(
                code="SESSION_NOT_FOUND",
                message="Realtime session was not found.",
                status_code=404,
                details={"session_id": request.session_id},
            )
        if session_row["conversation_id"] != conversation_id:
            raise ApiException(
                code="VALIDATION_ERROR",
                message="Session does not belong to the requested conversation.",
                status_code=400,
                details={"session_id": request.session_id, "conversation_id": conversation_id},
            )
        if not request.content.strip():
            raise ApiException(
                code="VALIDATION_ERROR",
                message="Message content must not be empty.",
                status_code=400,
            )
        if len(request.content) > settings.max_assistant_reply_chars and request.role == "assistant":
            raise ApiException(
                code="VALIDATION_ERROR",
                message="Assistant message exceeds configured maximum length.",
                status_code=400,
                details={"max_chars": settings.max_assistant_reply_chars},
            )

        message_id = str(uuid4())
        now = utc_now_iso()
        try:
            self.db.execute(
                """
                INSERT INTO messages (
                    id, conversation_id, session_id, turn_id, role, content, source,
                    is_final, provider_event_id, started_at, ended_at, metadata_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message_id,
                    conversation_id,
                    request.session_id,
                    request.turn_id,
                    request.role,
                    request.content,
                    request.source,
                    1 if request.is_final else 0,
                    request.provider_event_id,
                    request.started_at,
                    request.ended_at,
                    _json_dump(request.metadata),
                    now,
                ),
            )
            self.db.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
            self.db.execute(
                "UPDATE realtime_sessions SET last_active_at = ?, updated_at = ? WHERE id = ?",
                (now, now, request.session_id),
            )
            self.db.commit()
        except sqlite3.DatabaseError as exc:
            self.db.rollback()
            self.event_logs.log(
                event_type="message",
                event_name="message.save.failed",
                session_id=request.session_id,
                conversation_id=conversation_id,
                error_code="MESSAGE_SAVE_FAILED",
                error_message=str(exc),
            )
            raise ApiException(
                code="MESSAGE_SAVE_FAILED",
                message="Failed to save message.",
                status_code=500,
            ) from exc

        self.event_logs.log(
            event_type="message",
            event_name="message.save.success",
            session_id=request.session_id,
            conversation_id=conversation_id,
            payload={"message_id": message_id, "role": request.role, "source": request.source},
        )
        return SaveMessageResponse(
            message_id=message_id,
            conversation_id=conversation_id,
            session_id=request.session_id,
            turn_id=request.turn_id,
            created_at=now,
        )

    def get_detail(self, conversation_id: str, limit: int = 50, before: Optional[str] = None) -> ConversationDetail:
        limit = max(1, min(limit, 100))
        conversation = self.ensure_conversation(conversation_id)

        params: tuple
        if before:
            cursor = self.db.execute(
                "SELECT created_at FROM messages WHERE id = ? AND conversation_id = ?",
                (before, conversation_id),
            ).fetchone()
            if cursor is None:
                raise ApiException(
                    code="VALIDATION_ERROR",
                    message="Pagination cursor message was not found.",
                    status_code=400,
                    details={"before": before},
                )
            query = """
                SELECT * FROM messages
                WHERE conversation_id = ? AND created_at < ?
                ORDER BY created_at DESC
                LIMIT ?
            """
            params = (conversation_id, cursor["created_at"], limit + 1)
        else:
            query = """
                SELECT * FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            """
            params = (conversation_id, limit + 1)

        rows = self.db.execute(query, params).fetchall()
        has_more = len(rows) > limit
        selected_rows = list(reversed(rows[:limit]))
        messages = [
            ConversationMessage(
                message_id=row["id"],
                session_id=row["session_id"],
                turn_id=row["turn_id"],
                role=row["role"],
                content=row["content"],
                source=row["source"],
                is_final=bool(row["is_final"]),
                created_at=row["created_at"],
            )
            for row in selected_rows
        ]
        next_cursor = messages[0].message_id if has_more and messages else None
        return ConversationDetail(
            conversation_id=conversation["id"],
            title=conversation["title"],
            status=conversation["status"],
            created_at=conversation["created_at"],
            updated_at=conversation["updated_at"],
            messages=messages,
            has_more=has_more,
            next_cursor=next_cursor,
        )

    def list_conversations(self, limit: int = 20, cursor: Optional[str] = None) -> ConversationListResponse:
        limit = max(1, min(limit, 100))
        params: tuple
        if cursor:
            cursor_row = self.db.execute(
                "SELECT updated_at FROM conversations WHERE id = ?",
                (cursor,),
            ).fetchone()
            if cursor_row is None:
                raise ApiException(
                    code="VALIDATION_ERROR",
                    message="Pagination cursor conversation was not found.",
                    status_code=400,
                    details={"cursor": cursor},
                )
            query = "SELECT * FROM conversations WHERE updated_at < ? ORDER BY updated_at DESC LIMIT ?"
            params = (cursor_row["updated_at"], limit + 1)
        else:
            query = "SELECT * FROM conversations ORDER BY updated_at DESC LIMIT ?"
            params = (limit + 1,)

        rows = self.db.execute(query, params).fetchall()
        has_more = len(rows) > limit
        rows = rows[:limit]
        items: list[ConversationListItem] = []
        for row in rows:
            last_message = self.db.execute(
                """
                SELECT content FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (row["id"],),
            ).fetchone()
            items.append(
                ConversationListItem(
                    conversation_id=row["id"],
                    title=row["title"],
                    status=row["status"],
                    last_message=last_message["content"] if last_message else None,
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
            )
        next_cursor = items[-1].conversation_id if has_more and items else None
        return ConversationListResponse(items=items, has_more=has_more, next_cursor=next_cursor)
