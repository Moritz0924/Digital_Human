from __future__ import annotations

import asyncio

from app.adapters.digital_human.jimeng_adapter import JimengDigitalHumanAdapter
from app.core.settings import settings
from fastapi.testclient import TestClient

from app.db.session import init_db
from app.main import app
from app.services.jimeng.signature import build_volcengine_auth_headers


client = TestClient(app)


def test_mvp_realtime_conversation_flow():
    init_db()

    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["success"] is True

    session_payload = {
        "provider": "mock",
        "avatar_id": "mock_avatar",
        "voice_id": "mock_voice",
        "language": "zh-CN",
        "llm_provider": "provider_builtin",
        "stt_mode": "backend",
        "conversation_id": None,
        "metadata": {"client": "test"},
    }
    created = client.post("/api/v1/realtime/sessions", json=session_payload)
    assert created.status_code == 200
    body = created.json()
    assert body["success"] is True
    session = body["data"]
    assert session["connection"]["mode"] == "iframe"

    message_payload = {
        "session_id": session["session_id"],
        "turn_id": "turn_001",
        "role": "user",
        "content": "hello",
        "source": "manual_input",
        "is_final": True,
    }
    saved = client.post(
        f"/api/v1/conversations/{session['conversation_id']}/messages",
        json=message_payload,
    )
    assert saved.status_code == 200
    assert saved.json()["success"] is True

    assistant_payload = {
        "session_id": session["session_id"],
        "turn_id": "turn_001",
        "role": "assistant",
        "content": "hello from digital human",
        "source": "digital_human",
        "is_final": True,
    }
    assistant_saved = client.post(
        f"/api/v1/conversations/{session['conversation_id']}/messages",
        json=assistant_payload,
    )
    assert assistant_saved.status_code == 200
    assert assistant_saved.json()["success"] is True

    detail = client.get(f"/api/v1/conversations/{session['conversation_id']}")
    assert detail.status_code == 200
    messages = detail.json()["data"]["messages"]
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert messages[0]["content"] == "hello"
    assert messages[1]["source"] == "digital_human"

    spoken = client.post(
        f"/api/v1/realtime/sessions/{session['session_id']}/speak",
        json={"text": "hello from digital human", "interrupt": True},
    )
    assert spoken.status_code == 200
    assert spoken.json()["data"]["status"] == "speaking"

    synced = client.get(f"/api/v1/realtime/sessions/{session['session_id']}?sync_provider=true")
    assert synced.status_code == 200
    assert synced.json()["data"]["status"] == "connected"
    assert synced.json()["data"]["provider_raw_status"] == "mock_connected"

    closed = client.delete(f"/api/v1/realtime/sessions/{session['session_id']}")
    assert closed.status_code == 200
    assert closed.json()["data"]["status"] == "closed"

    rejected = client.post(
        f"/api/v1/realtime/sessions/{session['session_id']}/speak",
        json={"text": "closed session cannot speak"},
    )
    assert rejected.status_code == 400


def test_jimeng_signature_builds_volcengine_headers():
    from datetime import datetime, timezone

    headers = build_volcengine_auth_headers(
        access_key="ak",
        secret_key="sk",
        region="cn-north-1",
        service="cv",
        host="visual.volcengineapi.com",
        action="CVSubmitTask",
        version="2022-08-31",
        payload=b'{"req_key":"demo"}',
        now=datetime(2026, 5, 13, 12, 0, 0, tzinfo=timezone.utc),
    )

    assert headers["X-Date"] == "20260513T120000Z"
    assert headers["Content-Type"] == "application/json"
    assert headers["Host"] == "visual.volcengineapi.com"
    assert headers["Authorization"].startswith("HMAC-SHA256 Credential=ak/20260513/cn-north-1/cv/request")
    assert "SignedHeaders=content-type;host;x-date" in headers["Authorization"]


def test_backend_stt_mock_recognize():
    init_db()

    response = client.post(
        "/api/v1/stt/recognize",
        files={"file": ("voice.webm", b"fake-audio-bytes", "audio/webm")},
        data={"language": "zh-CN"},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["provider"] == "mock"
    assert data["language"] == "zh-CN"
    assert data["text"]


def test_speak_rejects_empty_text():
    init_db()

    created = client.post(
        "/api/v1/realtime/sessions",
        json={
            "provider": "mock",
            "avatar_id": "mock_avatar",
            "voice_id": "mock_voice",
            "language": "zh-CN",
            "llm_provider": "provider_builtin",
            "stt_mode": "backend",
            "conversation_id": None,
            "metadata": {"client": "test"},
        },
    )
    session = created.json()["data"]

    response = client.post(
        f"/api/v1/realtime/sessions/{session['session_id']}/speak",
        json={"text": "   "},
    )

    assert response.status_code == 400


def test_jimeng_adapter_builds_submit_and_query_bodies():
    old_settings = {
        "jimeng_access_key": settings.jimeng_access_key,
        "jimeng_secret_key": settings.jimeng_secret_key,
        "jimeng_default_image_url": settings.jimeng_default_image_url,
        "jimeng_create_role_payload_json": settings.jimeng_create_role_payload_json,
        "jimeng_video_payload_json": settings.jimeng_video_payload_json,
        "jimeng_query_payload_json": settings.jimeng_query_payload_json,
    }
    for key, value in {
        "jimeng_access_key": "ak",
        "jimeng_secret_key": "sk",
        "jimeng_default_image_url": "https://example.test/avatar.png",
        "jimeng_create_role_payload_json": "",
        "jimeng_video_payload_json": "",
        "jimeng_query_payload_json": "",
    }.items():
        object.__setattr__(settings, key, value)

    calls = []

    async def fake_call_action(action, body, failure_code="PROVIDER_SESSION_CREATE_FAILED"):
        calls.append((action, body, failure_code))
        if action == settings.jimeng_submit_action and body["req_key"] == settings.jimeng_create_role_req_key:
            return {"task_id": "role_task_001"}
        if action == settings.jimeng_submit_action and body["req_key"] == settings.jimeng_video_req_key:
            return {"task_id": "video_task_001"}
        if action == settings.jimeng_query_action and body["req_key"] == settings.jimeng_create_role_req_key:
            return {"status": "done"}
        if action == settings.jimeng_query_action and body["req_key"] == settings.jimeng_video_req_key:
            return {"status": "done", "video_url": "https://example.test/video.mp4"}
        return {}

    adapter = JimengDigitalHumanAdapter()
    adapter._call_action = fake_call_action  # type: ignore[method-assign]

    try:
        session = asyncio.run(
            adapter.create_session(
                avatar_id="avatar_unused",
                voice_id=None,
                language="zh-CN",
                llm_provider="provider_builtin",
                metadata={"client": "test"},
            )
        )
        status = asyncio.run(adapter.get_session_status("role_task_001"))
        drive = asyncio.run(adapter.speak_text("role_task_001", "hello", interrupt=True))
        drive_status = asyncio.run(adapter.get_drive_status("role_task_001", "video_task_001"))
    finally:
        for key, value in old_settings.items():
            object.__setattr__(settings, key, value)

    assert session.provider_session_id == "role_task_001"
    assert session.connection.sdk is not None
    assert session.connection.sdk.vendor == "jimeng"
    assert session.connection.sdk.init_payload["image_url"] == "https://example.test/avatar.png"
    assert status.status == "connected"
    assert drive.drive_id == "video_task_001"
    assert drive.payload is not None
    assert drive.payload["provider"] == "jimeng"
    assert drive_status.status == "completed"
    assert drive_status.video_url == "https://example.test/video.mp4"

    create_body = calls[0][1]
    assert calls[0][0] == "CVSubmitTask"
    assert create_body["req_key"] == "jimeng_realman_avatar_picture_create_role_omni"
    assert create_body["image_urls"] == ["https://example.test/avatar.png"]

    drive_body = calls[2][1]
    assert calls[1][0] == "CVGetResult"
    assert calls[2][0] == "CVSubmitTask"
    assert drive_body["req_key"] == "jimeng_realman_avatar_picture_omni_v2"
    assert drive_body["role_task_id"] == "role_task_001"
    assert drive_body["text"] == "hello"
    assert calls[3][0] == "CVGetResult"
