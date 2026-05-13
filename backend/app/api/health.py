from __future__ import annotations

from fastapi import APIRouter, Request

from app.core.errors import success_response
from app.core.settings import settings
from app.core.time import utc_now_iso
from app.schemas.api_contract import HealthResponse


router = APIRouter(tags=["health"])


@router.get("/health")
def health(request: Request):
    return success_response(
        request,
        HealthResponse(version=settings.app_version, time=utc_now_iso()),
    )

