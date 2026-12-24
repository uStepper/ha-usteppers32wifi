"""Async REST client for the uStepper S32 WiFi Shield firmware."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=12)


class ShieldApiError(Exception):
    """Base error raised by the shield API client."""


class ShieldConnectionError(ShieldApiError):
    """The shield could not be reached."""


class ShieldAuthError(ShieldApiError):
    """The admin password was rejected."""


class ShieldSetupRequired(ShieldApiError):
    """The shield is still in first-time setup mode."""


def normalize_host(host: str) -> str:
    """Normalize a host or base URL entered by the user."""
    host = host.strip().rstrip("/")
    if not host.startswith(("http://", "https://")):
        host = f"http://{host}"
    return host


class ShieldClient:
    """Small async client around the shield's local REST API.

    The session token changes on every boot/OTA. The client logs in lazily and
    transparently retries one request after a 401.
    """

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        password: str,
    ) -> None:
        self._session = session
        self.base_url = normalize_host(host)
        self._password = password
        self._token = ""

    async def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        *,
        auth: bool = True,
        retry_auth: bool = True,
    ) -> Any:
        headers: dict[str, str] = {}
        if auth and self._token:
            headers["X-Auth"] = self._token
        try:
            async with self._session.request(
                method,
                f"{self.base_url}{path}",
                json=payload,
                headers=headers,
                timeout=REQUEST_TIMEOUT,
            ) as response:
                text = await response.text()
                try:
                    data = json.loads(text) if text else {}
                except (TypeError, ValueError):
                    data = {}

                if response.status == 401 and auth and retry_auth:
                    await self.async_login()
                    return await self._request(
                        method, path, payload, auth=auth, retry_auth=False
                    )

                if response.status >= 400:
                    message = (
                        data.get("error")
                        if isinstance(data, dict)
                        else None
                    ) or f"HTTP {response.status}"
                    if response.status in (401, 403):
                        raise ShieldAuthError(str(message))
                    raise ShieldApiError(str(message))
                return data
        except ShieldApiError:
            raise
        except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as err:
            raise ShieldConnectionError(str(err)) from err

    async def async_login(self) -> str:
        """Exchange the admin password for a boot session token."""
        data = await self._request(
            "POST",
            "/api/login",
            {"password": self._password},
            auth=False,
            retry_auth=False,
        )
        token = data.get("token") if isinstance(data, dict) else None
        if not token:
            raise ShieldAuthError("Login returned no session token")
        self._token = str(token)
        return self._token

    async def async_get_info(self) -> dict[str, Any]:
        data = await self._request("GET", "/api/info", auth=False)
        return data if isinstance(data, dict) else {}

    async def async_get_status(self) -> dict[str, Any]:
        if not self._token:
            await self.async_login()
        data = await self._request("GET", "/api/status")
        if not isinstance(data, dict):
            raise ShieldApiError("Invalid status response")
        return data

    async def async_post(self, path: str, payload: dict[str, Any] | None = None) -> Any:
        return await self._request("POST", path, payload or {})

    async def async_get(self, path: str) -> Any:
        return await self._request("GET", path)

    async def async_probe(self) -> tuple[dict[str, Any], dict[str, Any]]:
        """Validate host/password and return (info, status)."""
        info = await self.async_get_info()
        if not info.get("configured"):
            raise ShieldSetupRequired(
                "Complete the shield's first-time browser setup before adding it to Home Assistant"
            )
        await self.async_login()
        status = await self.async_get_status()
        return info, status
