from __future__ import annotations

from app.adapters.digital_human.base import DigitalHumanAdapter
from app.adapters.digital_human.jimeng_adapter import JimengDigitalHumanAdapter
from app.adapters.digital_human.mock_adapter import MockDigitalHumanAdapter
from app.core.errors import ApiException
from app.core.settings import settings


def get_digital_human_adapter(provider: str) -> DigitalHumanAdapter:
    normalized_provider = provider.strip().lower()
    if normalized_provider == "mock":
        return MockDigitalHumanAdapter()

    configured_provider = settings.digital_human_provider.strip().lower()
    jimeng_aliases = {"jimeng", "jimengai", "dreamina", "volcengine"}
    provider_matches_config = normalized_provider == configured_provider or (
        normalized_provider in jimeng_aliases and configured_provider in jimeng_aliases
    )
    if not provider_matches_config:
        raise ApiException(
            code="PROVIDER_NOT_CONFIGURED",
            message="Digital human provider is not configured.",
            status_code=400,
            details={"provider": provider},
        )

    if normalized_provider in jimeng_aliases:
        return JimengDigitalHumanAdapter()

    if not settings.digital_human_api_key:
        raise ApiException(
            code="PROVIDER_NOT_CONFIGURED",
            message="Digital human provider API key is missing.",
            status_code=400,
            details={"provider": provider},
        )

    raise ApiException(
        code="NOT_IMPLEMENTED",
        message="Real digital human provider adapter is not implemented yet.",
        status_code=501,
        details={"provider": provider, "base_url_configured": bool(settings.digital_human_base_url)},
    )
