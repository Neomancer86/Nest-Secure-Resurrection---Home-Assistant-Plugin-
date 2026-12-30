"""Client for the nest-secure-resurrection REST and event-stream API."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import aiohttp


class ApiError(Exception):
    """The server could not be reached or refused a request."""


class AuthError(ApiError):
    """The access token was rejected."""


class NestSecureClient:
    def __init__(self, session: aiohttp.ClientSession, url: str, token: str) -> None:
        self._session = session
        self.url = url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {token}"}

    async def _request(self, method: str, path: str, body: dict | None = None) -> dict[str, Any]:
        try:
            async with self._session.request(
                method,
                f"{self.url}{path}",
                json=body,
                headers=self._headers,
                timeout=aiohttp.ClientTimeout(total=40),
            ) as resp:
                if resp.status == 401:
                    raise AuthError("Access token rejected")
                data = await resp.json(content_type=None)
                if resp.status >= 400:
                    detail = data if isinstance(data, dict) else {}
                    raise ApiError(detail.get("error") or detail.get("detail") or f"HTTP {resp.status}")
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise ApiError(f"Cannot talk to server: {err}") from err
        if not isinstance(data, dict):
            raise ApiError("Unexpected reply from server")
        return data

    async def status(self) -> dict[str, Any]:
        return await self._request("GET", "/api/v1/status")

    async def history(self) -> list[dict[str, Any]]:
        return (await self._request("GET", "/api/v1/history?limit=50")).get("events") or []

    async def tags(self) -> list[dict[str, Any]]:
        return (await self._request("GET", "/api/v1/nfc-tags")).get("tags") or []

    async def set_guard_option(self, key: str, value: Any) -> None:
        await self._request("PUT", "/api/v1/guard-options", {key: value})

    async def set_detect_setting(self, node_id: str, key: str, value: Any) -> None:
        await self._request("PUT", f"/api/v1/detects/{node_id}/settings", {key: value})

    async def motion_test(self, enabled: bool) -> None:
        await self._request("POST", "/api/v1/command/motion-test", {"enabled": enabled})

    async def arm(self, mode: str, pin: str | None) -> None:
        body = {"mode": mode}
        if pin:
            body["pin"] = pin
        await self._request("POST", "/api/v1/command/arm", body)

    async def disarm(self, pin: str) -> None:
        await self._request("POST", "/api/v1/command/disarm", {"pin": pin})

    async def panic(self, action: str, pin: str | None = None) -> None:
        body = {"action": action}
        if pin:
            body["pin"] = pin
        await self._request("POST", "/api/v1/command/panic", body)

    async def events(self) -> AsyncIterator[dict[str, Any]]:
        """Yield each full status pushed by the server."""
        timeout = aiohttp.ClientTimeout(total=None, sock_connect=10, sock_read=150)
        async with self._session.get(
            f"{self.url}/api/v1/events", headers=self._headers, timeout=timeout
        ) as resp:
            if resp.status == 401:
                raise AuthError("Access token rejected")
            resp.raise_for_status()
            event = None
            buffer = b""
            # Split lines here: a status frame can exceed aiohttp's line limit.
            async for chunk in resp.content.iter_any():
                buffer += chunk
                *lines, buffer = buffer.split(b"\n")
                for raw in lines:
                    line = raw.decode("utf-8").rstrip("\r")
                    if line.startswith("event:"):
                        event = line[6:].strip()
                    elif line.startswith("data:") and event == "state":
                        yield json.loads(line[5:])
