from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timezone
from typing import Mapping
from urllib.parse import quote


ALGORITHM = "HMAC-SHA256"
SIGNED_HEADERS = "content-type;host;x-date"


def _hmac_sha256(key: bytes, value: str) -> bytes:
    return hmac.new(key, value.encode("utf-8"), hashlib.sha256).digest()


def _canonical_query(params: Mapping[str, str]) -> str:
    parts = []
    for key in sorted(params):
        parts.append(f"{quote(key, safe='-_.~')}={quote(str(params[key]), safe='-_.~')}")
    return "&".join(parts)


def _signing_key(secret_key: str, date: str, region: str, service: str) -> bytes:
    date_key = _hmac_sha256(secret_key.encode("utf-8"), date)
    region_key = _hmac_sha256(date_key, region)
    service_key = _hmac_sha256(region_key, service)
    return _hmac_sha256(service_key, "request")


def build_volcengine_auth_headers(
    *,
    access_key: str,
    secret_key: str,
    region: str,
    service: str,
    host: str,
    action: str,
    version: str,
    payload: bytes,
    now: datetime | None = None,
) -> dict[str, str]:
    request_time = now or datetime.now(timezone.utc)
    request_time = request_time.astimezone(timezone.utc)
    x_date = request_time.strftime("%Y%m%dT%H%M%SZ")
    short_date = request_time.strftime("%Y%m%d")
    query = _canonical_query({"Action": action, "Version": version})
    payload_hash = hashlib.sha256(payload).hexdigest()
    canonical_headers = (
        "content-type:application/json\n"
        f"host:{host}\n"
        f"x-date:{x_date}\n"
    )
    canonical_request = "\n".join(
        [
            "POST",
            "/",
            query,
            canonical_headers,
            SIGNED_HEADERS,
            payload_hash,
        ]
    )
    credential_scope = f"{short_date}/{region}/{service}/request"
    string_to_sign = "\n".join(
        [
            ALGORITHM,
            x_date,
            credential_scope,
            hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
        ]
    )
    signature = hmac.new(
        _signing_key(secret_key, short_date, region, service),
        string_to_sign.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    authorization = (
        f"{ALGORITHM} Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={SIGNED_HEADERS}, Signature={signature}"
    )
    return {
        "Authorization": authorization,
        "Content-Type": "application/json",
        "Host": host,
        "X-Date": x_date,
    }

