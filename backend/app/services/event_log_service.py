from __future__ import annotations

import json
import sqlite3
from uuid import uuid4
from typing import Optional

from app.core.time import utc_now_iso
from app.schemas.api_contract import ClientEventLogRequest, ClientEventLogResponse


def _json_dump(value: Optional[dict]) -> Optional[str]:
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False, default=str)


class EventLogService:
    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db

    def log(
        self,
        event_type: str,
        event_name: str,
        session_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        payload: Optional[dict] = None,
        latency_ms: Optional[int] = None,
        error_code: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> None:
        self.db.execute(
            """
            INSERT INTO event_logs (
                id, session_id, conversation_id, event_type, event_name, payload_json,
                latency_ms, error_code, error_message, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid4()),
                session_id,
                conversation_id,
                event_type,
                event_name,
                _json_dump(payload),
                latency_ms,
                error_code,
                error_message,
                utc_now_iso(),
            ),
        )
        self.db.commit()

    def save_client_event(self, request: ClientEventLogRequest) -> ClientEventLogResponse:
        self.log(
            event_type=request.event_type,
            event_name=request.event_name,
            session_id=request.session_id,
            conversation_id=request.conversation_id,
            payload={"payload": request.payload, "occurred_at": request.occurred_at},
        )
        return ClientEventLogResponse(logged=True)
