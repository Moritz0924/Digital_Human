from __future__ import annotations

import json
import sqlite3
from uuid import uuid4

from app.adapters.digital_human.factory import get_digital_human_adapter
from app.core.errors import ApiException
from app.core.time import utc_now_iso
from app.schemas.api_contract import (
    CloseRealtimeSessionResponse,
    CreateRealtimeSessionRequest,
    CreateRealtimeSessionResponse,
    InterruptRealtimeSessionResponse,
    RealtimeSessionDetail,
    RealtimeDriveStatusResponse,
    SpeakRealtimeSessionRequest,
    SpeakRealtimeSessionResponse,
)
from app.services.conversation_service import ConversationService
from app.services.event_log_service import EventLogService


def _json_dump(value) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def _provider_metadata(connection) -> dict:
    sdk = getattr(connection, "sdk", None)
    if not sdk:
        return {}
    payload = sdk.init_payload or {}
    if sdk.vendor == "jimeng":
        return {
            "provider": "jimeng",
            "role_task_id": payload.get("role_task_id"),
            "image_url": payload.get("image_url"),
            "video_req_key": payload.get("video_req_key"),
        }
    return {}


class RealtimeSessionService:
    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        self.conversations = ConversationService(db)
        self.event_logs = EventLogService(db)

    def _get_row(self, session_id: str) -> sqlite3.Row:
        row = self.db.execute(
            "SELECT * FROM realtime_sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
        if row is None:
            raise ApiException(
                code="SESSION_NOT_FOUND",
                message="Realtime session was not found.",
                status_code=404,
                details={"session_id": session_id},
            )
        return row

    def _row_to_detail(
        self,
        row: sqlite3.Row,
        *,
        provider_raw_status=None,
        fail_reason: str | None = None,
    ) -> RealtimeSessionDetail:
        return RealtimeSessionDetail(
            session_id=row["id"],
            conversation_id=row["conversation_id"],
            provider=row["provider_name"],
            provider_session_id=row["provider_session_id"],
            status=row["status"],
            started_at=row["started_at"],
            last_active_at=row["last_active_at"],
            ended_at=row["ended_at"],
            provider_raw_status=provider_raw_status,
            fail_reason=fail_reason,
        )

    async def create_session(self, request: CreateRealtimeSessionRequest) -> CreateRealtimeSessionResponse:
        adapter = get_digital_human_adapter(request.provider)
        if request.conversation_id is not None:
            self.conversations.ensure_conversation(request.conversation_id)

        self.event_logs.log(
            event_type="session",
            event_name="session.create.start",
            conversation_id=request.conversation_id,
            payload={"provider": request.provider, "avatar_id": request.avatar_id},
        )

        provider_session = await adapter.create_session(
            avatar_id=request.avatar_id,
            voice_id=request.voice_id,
            language=request.language,
            llm_provider=request.llm_provider,
            metadata=request.metadata,
        )

        conversation_id = request.conversation_id or self.conversations.create_conversation()
        session_id = str(uuid4())
        now = utc_now_iso()
        metadata_json = {
            **(request.metadata or {}),
            **_provider_metadata(provider_session.connection),
            "digital_human_id": request.avatar_id,
            "timbre_id": request.voice_id,
        }
        try:
            self.db.execute(
                """
                INSERT INTO realtime_sessions (
                    id, conversation_id, provider_name, provider_session_id, avatar_id, voice_id,
                    language, llm_provider, stt_mode, status, connection_json, metadata_json,
                    started_at, last_active_at, ended_at, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    conversation_id,
                    request.provider,
                    provider_session.provider_session_id,
                    request.avatar_id,
                    request.voice_id,
                    request.language,
                    request.llm_provider,
                    request.stt_mode,
                    provider_session.status,
                    _json_dump(provider_session.connection.model_dump(mode="json")),
                    _json_dump(metadata_json),
                    now,
                    now,
                    None,
                    now,
                    now,
                ),
            )
            self.db.commit()
        except sqlite3.DatabaseError as exc:
            self.db.rollback()
            await adapter.close_session(provider_session.provider_session_id)
            self.event_logs.log(
                event_type="session",
                event_name="session.create.failed",
                conversation_id=conversation_id,
                error_code="PROVIDER_SESSION_CREATE_FAILED",
                error_message=str(exc),
            )
            raise ApiException(
                code="PROVIDER_SESSION_CREATE_FAILED",
                message="Failed to create realtime session.",
                status_code=500,
            ) from exc

        self.event_logs.log(
            event_type="session",
            event_name="session.create.success",
            session_id=session_id,
            conversation_id=conversation_id,
            payload={"provider": request.provider, "provider_session_id": provider_session.provider_session_id},
        )

        return CreateRealtimeSessionResponse(
            session_id=session_id,
            conversation_id=conversation_id,
            provider=request.provider,
            provider_session_id=provider_session.provider_session_id,
            status=provider_session.status,  # type: ignore[arg-type]
            stt_mode=request.stt_mode,
            connection=provider_session.connection,
            created_at=now,
        )

    def get_session(self, session_id: str) -> RealtimeSessionDetail:
        row = self._get_row(session_id)
        return self._row_to_detail(row)

    async def get_session_with_provider_status(self, session_id: str) -> RealtimeSessionDetail:
        row = self._get_row(session_id)
        if row["status"] == "closed":
            return self._row_to_detail(row)

        adapter = get_digital_human_adapter(row["provider_name"])
        try:
            provider_status = await adapter.get_session_status(row["provider_session_id"])
        except NotImplementedError:
            return self._row_to_detail(row)

        now = utc_now_iso()
        self.db.execute(
            """
            UPDATE realtime_sessions
            SET status = ?, last_active_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (provider_status.status, now, now, session_id),
        )
        self.db.commit()

        self.event_logs.log(
            event_type="session",
            event_name="session.status.synced",
            session_id=session_id,
            conversation_id=row["conversation_id"],
            payload={
                "provider": row["provider_name"],
                "provider_session_id": row["provider_session_id"],
                "status": provider_status.status,
                "raw_status": provider_status.raw_status,
                "fail_reason": provider_status.fail_reason,
            },
        )

        synced_row = self._get_row(session_id)
        return self._row_to_detail(
            synced_row,
            provider_raw_status=provider_status.raw_status,
            fail_reason=provider_status.fail_reason,
        )

    async def close_session(self, session_id: str) -> CloseRealtimeSessionResponse:
        row = self._get_row(session_id)
        ended_at = row["ended_at"] or utc_now_iso()
        if row["status"] != "closed":
            adapter = get_digital_human_adapter(row["provider_name"])
            try:
                await adapter.close_session(row["provider_session_id"])
            except ApiException:
                raise
            except Exception as exc:
                self.event_logs.log(
                    event_type="session",
                    event_name="session.close.failed",
                    session_id=session_id,
                    conversation_id=row["conversation_id"],
                    error_code="PROVIDER_SESSION_CLOSE_FAILED",
                    error_message=str(exc),
                )
                raise ApiException(
                    code="PROVIDER_SESSION_CLOSE_FAILED",
                    message="Failed to close provider session.",
                    status_code=502,
                ) from exc

            now = ended_at
            self.db.execute(
                """
                UPDATE realtime_sessions
                SET status = ?, ended_at = ?, last_active_at = ?, updated_at = ?
                WHERE id = ?
                """,
                ("closed", ended_at, now, now, session_id),
            )
            self.db.commit()
            self.event_logs.log(
                event_type="session",
                event_name="session.closed",
                session_id=session_id,
                conversation_id=row["conversation_id"],
            )

        return CloseRealtimeSessionResponse(session_id=session_id, status="closed", ended_at=ended_at)

    async def interrupt_session(self, session_id: str, reason: str) -> InterruptRealtimeSessionResponse:
        row = self._get_row(session_id)
        if row["status"] == "closed":
            raise ApiException(
                code="VALIDATION_ERROR",
                message="Closed sessions cannot be interrupted.",
                status_code=400,
                details={"session_id": session_id},
            )
        adapter = get_digital_human_adapter(row["provider_name"])
        try:
            await adapter.interrupt(row["provider_session_id"], reason)
        except NotImplementedError:
            raise ApiException(
                code="NOT_IMPLEMENTED",
                message="The provider does not support interrupt yet.",
                status_code=501,
                details={"provider": row["provider_name"]},
            )
        now = utc_now_iso()
        self.db.execute(
            """
            UPDATE realtime_sessions
            SET status = ?, last_active_at = ?, updated_at = ?
            WHERE id = ?
            """,
            ("interrupted", now, now, session_id),
        )
        self.db.commit()
        self.event_logs.log(
            event_type="session",
            event_name="session.interrupted",
            session_id=session_id,
            conversation_id=row["conversation_id"],
            payload={"reason": reason},
        )
        return InterruptRealtimeSessionResponse(session_id=session_id, status="interrupted")

    async def speak_session(
        self,
        session_id: str,
        payload: SpeakRealtimeSessionRequest,
    ) -> SpeakRealtimeSessionResponse:
        row = self._get_row(session_id)
        if row["status"] == "closed":
            raise ApiException(
                code="VALIDATION_ERROR",
                message="Closed sessions cannot speak.",
                status_code=400,
                details={"session_id": session_id},
            )

        text = payload.text.strip()
        if not text:
            raise ApiException(
                code="VALIDATION_ERROR",
                message="Speak text must not be empty.",
                status_code=400,
            )
        if len(text) > self._max_reply_chars():
            text = text[: self._max_reply_chars()]

        adapter = get_digital_human_adapter(row["provider_name"])
        drive_result = await adapter.speak_text(
            row["provider_session_id"],
            text,
            voice_id=payload.voice_id or row["voice_id"],
            interrupt=payload.interrupt,
            speech_rate=payload.speech_rate,
            pitch_rate=payload.pitch_rate,
            volume=payload.volume,
        )

        now = utc_now_iso()
        self.db.execute(
            """
            UPDATE realtime_sessions
            SET status = ?, last_active_at = ?, updated_at = ?
            WHERE id = ?
            """,
            ("speaking", now, now, session_id),
        )
        self.db.commit()
        self.event_logs.log(
            event_type="session",
            event_name="session.speak",
            session_id=session_id,
            conversation_id=row["conversation_id"],
            payload={
                "provider": row["provider_name"],
                "provider_session_id": row["provider_session_id"],
                "drive_id": drive_result.drive_id,
                "text_length": len(text),
            },
        )

        return SpeakRealtimeSessionResponse(
            session_id=session_id,
            provider_session_id=row["provider_session_id"],
            drive_id=drive_result.drive_id,
            status="speaking",
            provider_payload=drive_result.payload,
        )

    async def get_drive_status(self, session_id: str, drive_id: str) -> RealtimeDriveStatusResponse:
        row = self._get_row(session_id)
        adapter = get_digital_human_adapter(row["provider_name"])
        try:
            drive_status = await adapter.get_drive_status(row["provider_session_id"], drive_id)
        except NotImplementedError:
            raise ApiException(
                code="NOT_IMPLEMENTED",
                message="The provider does not support drive status query.",
                status_code=501,
                details={"provider": row["provider_name"]},
            )

        self.event_logs.log(
            event_type="session",
            event_name="session.drive_status.synced",
            session_id=session_id,
            conversation_id=row["conversation_id"],
            payload={
                "provider": row["provider_name"],
                "provider_session_id": row["provider_session_id"],
                "drive_id": drive_status.drive_id,
                "status": drive_status.status,
                "video_url": drive_status.video_url,
                "raw_status": drive_status.raw_status,
            },
        )

        return RealtimeDriveStatusResponse(
            session_id=session_id,
            provider_session_id=row["provider_session_id"],
            drive_id=drive_status.drive_id,
            status=drive_status.status,
            video_url=drive_status.video_url,
            video_urls=drive_status.video_urls or [],
            provider_raw_status=drive_status.raw_status,
            fail_reason=drive_status.fail_reason,
            provider_payload=drive_status.payload,
        )

    def _max_reply_chars(self) -> int:
        from app.core.settings import settings

        return max(1, settings.max_assistant_reply_chars)
