from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from app.core.errors import ApiException
from app.services.jimeng.signature import build_volcengine_auth_headers


SUCCESS_CODES = {0, 10000, "0", "10000", "Success", "success"}


class JimengApiClient:
    def __init__(
        self,
        *,
        endpoint: str,
        access_key: str,
        secret_key: str,
        region: str,
        service: str,
        version: str,
        timeout_seconds: int = 15,
    ) -> None:
        parsed = urllib.parse.urlparse(endpoint)
        if not parsed.scheme or not parsed.netloc:
            raise ApiException(
                code="PROVIDER_NOT_CONFIGURED",
                message="JIMENG_API_ENDPOINT must be an absolute URL.",
                status_code=400,
                details={"endpoint": endpoint},
            )
        self.endpoint = endpoint.rstrip("/") + "/"
        self.host = parsed.netloc
        self.access_key = access_key
        self.secret_key = secret_key
        self.region = region
        self.service = service
        self.version = version
        self.timeout_seconds = timeout_seconds

    def _action_url(self, action: str) -> str:
        query = urllib.parse.urlencode({"Action": action, "Version": self.version})
        return f"{self.endpoint}?{query}"

    async def post_action(
        self,
        action: str,
        body: dict[str, Any],
        *,
        failure_code: str,
    ) -> dict[str, Any]:
        payload = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        headers = build_volcengine_auth_headers(
            access_key=self.access_key,
            secret_key=self.secret_key,
            region=self.region,
            service=self.service,
            host=self.host,
            action=action,
            version=self.version,
            payload=payload,
        )
        parsed = await self._post_json(self._action_url(action), payload, headers, failure_code)
        return self._extract_data(parsed, failure_code)

    async def _post_json(
        self,
        url: str,
        payload: bytes,
        headers: dict[str, str],
        failure_code: str,
    ) -> dict[str, Any]:
        def send_request() -> dict[str, Any]:
            request = urllib.request.Request(url, data=payload, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                    text = response.read().decode("utf-8")
            except urllib.error.HTTPError as exc:
                error_text = exc.read().decode("utf-8", errors="replace")
                raise ApiException(
                    code=failure_code,
                    message="Jimeng API returned an HTTP error.",
                    status_code=502,
                    details={"status": exc.code, "body": error_text[:500]},
                ) from exc
            except urllib.error.URLError as exc:
                raise ApiException(
                    code="PROVIDER_CONNECTION_FAILED",
                    message="Failed to connect to Jimeng API.",
                    status_code=502,
                    details={"reason": str(exc.reason)},
                ) from exc

            try:
                parsed = json.loads(text)
            except json.JSONDecodeError as exc:
                raise ApiException(
                    code=failure_code,
                    message="Jimeng API returned a non-JSON response.",
                    status_code=502,
                    details={"body": text[:500]},
                ) from exc
            if not isinstance(parsed, dict):
                raise ApiException(
                    code=failure_code,
                    message="Jimeng API response must be a JSON object.",
                    status_code=502,
                )
            return parsed

        return await asyncio.to_thread(send_request)

    def _extract_data(self, parsed: dict[str, Any], failure_code: str) -> dict[str, Any]:
        metadata = parsed.get("ResponseMetadata")
        if isinstance(metadata, dict) and metadata.get("Error"):
            error = metadata["Error"]
            raise ApiException(
                code=failure_code,
                message=str(error.get("Message") or "Jimeng API request failed."),
                status_code=502,
                details={
                    "jimeng_code": error.get("Code"),
                    "request_id": metadata.get("RequestId"),
                },
            )

        code = parsed.get("code", parsed.get("Code"))
        if code not in (None, *SUCCESS_CODES):
            raise ApiException(
                code=failure_code,
                message=str(parsed.get("message") or parsed.get("Message") or "Jimeng API request failed."),
                status_code=502,
                details={"jimeng_code": code, "request_id": parsed.get("request_id") or parsed.get("RequestId")},
            )

        data = parsed.get("data")
        if data is None:
            data = parsed.get("Data")
        if data is None:
            data = parsed.get("Result")
        if data is None:
            data = {}
        if not isinstance(data, dict):
            raise ApiException(
                code=failure_code,
                message="Jimeng API data field must be an object.",
                status_code=502,
                details={"jimeng_code": code},
            )
        return {
            **data,
            "_raw_response": parsed,
            "_request_id": parsed.get("request_id") or parsed.get("RequestId") or (metadata or {}).get("RequestId"),
        }

