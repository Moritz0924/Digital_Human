from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterator

from app.core.settings import settings


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS realtime_sessions (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    provider_name TEXT NOT NULL,
    provider_session_id TEXT NOT NULL,
    avatar_id TEXT NOT NULL,
    voice_id TEXT,
    language TEXT NOT NULL,
    llm_provider TEXT NOT NULL,
    stt_mode TEXT NOT NULL,
    status TEXT NOT NULL,
    connection_json TEXT NOT NULL,
    metadata_json TEXT,
    started_at TEXT NOT NULL,
    last_active_at TEXT NOT NULL,
    ended_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
);

CREATE INDEX IF NOT EXISTS idx_realtime_sessions_conversation_id
    ON realtime_sessions (conversation_id);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    turn_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    source TEXT NOT NULL,
    is_final INTEGER NOT NULL,
    provider_event_id TEXT,
    started_at TEXT,
    ended_at TEXT,
    metadata_json TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id),
    FOREIGN KEY (session_id) REFERENCES realtime_sessions(id)
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation_created
    ON messages (conversation_id, created_at);

CREATE TABLE IF NOT EXISTS event_logs (
    id TEXT PRIMARY KEY,
    session_id TEXT,
    conversation_id TEXT,
    event_type TEXT NOT NULL,
    event_name TEXT NOT NULL,
    payload_json TEXT,
    latency_ms INTEGER,
    error_code TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_event_logs_session_created
    ON event_logs (session_id, created_at);

CREATE TABLE IF NOT EXISTS provider_configs (
    id TEXT PRIMARY KEY,
    provider_type TEXT NOT NULL,
    provider_name TEXT NOT NULL,
    api_key_encrypted TEXT NOT NULL,
    base_url TEXT,
    default_avatar_id TEXT,
    default_voice_id TEXT,
    enabled INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def _connect(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(database_path), check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db() -> None:
    with _connect(settings.sqlite_path) as connection:
        connection.executescript(SCHEMA_SQL)
        connection.commit()


def get_db() -> Iterator[sqlite3.Connection]:
    connection = _connect(settings.sqlite_path)
    try:
        yield connection
    finally:
        connection.close()

