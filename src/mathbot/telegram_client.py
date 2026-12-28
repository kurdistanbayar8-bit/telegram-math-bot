"""Minimal Telegram Bot API client built on the standard library."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

DEFAULT_API_BASE = "https://api.telegram.org"


class TelegramApiError(RuntimeError):
    """Raised when a Telegram Bot API call fails."""

    def __init__(self, method: str, code: int | None, description: str):
        super().__init__(f"Telegram API {method} failed ({code}): {description}")
        self.method = method
        self.code = code
        self.description = description


class TelegramClient:
    """Small Bot API client that only exposes what the math bot needs."""

    def __init__(self, token: str, *, api_base: str = DEFAULT_API_BASE, timeout: float = 40.0):
        token = token.strip()
        if not token:
            raise ValueError("A Telegram bot token is required.")
        self._token = token
        self._api_base = api_base.rstrip("/")
        self._timeout = timeout

    def _call(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        timeout: float | None = None,
    ) -> Any:
        url = f"{self._api_base}/bot{self._token}/{method}"
        data = json.dumps(params or {}).encode("utf-8")
        request = urllib.request.Request(
            url, data=data, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(
                request, timeout=self._timeout if timeout is None else timeout
            ) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            description = str(exc.reason)
            try:
                error_payload = json.loads(exc.read().decode("utf-8"))
                description = str(error_payload.get("description", description))
            except Exception:  # noqa: BLE001 - keep the HTTP reason as fallback
                pass
            raise TelegramApiError(method, exc.code, description) from exc
        except urllib.error.URLError as exc:
            raise TelegramApiError(method, None, f"network error: {exc.reason}") from exc
        except TimeoutError as exc:
            raise TelegramApiError(method, None, "request timed out") from exc
        if not isinstance(payload, dict) or not payload.get("ok"):
            code = payload.get("error_code") if isinstance(payload, dict) else None
            description = payload.get("description") if isinstance(payload, dict) else "unexpected response"
            raise TelegramApiError(method, code, str(description))
        return payload.get("result")

    def get_me(self) -> dict[str, Any]:
        return self._call("getMe")

    def get_updates(
        self,
        offset: int | None = None,
        timeout: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "timeout": timeout,
            "limit": limit,
            "allowed_updates": ["message"],
        }
        if offset is not None:
            params["offset"] = offset
        result = self._call("getUpdates", params, timeout=max(self._timeout, timeout + 10))
        return result or []

    def send_message(
        self,
        chat_id: int | str,
        text: str,
        reply_to_message_id: int | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"chat_id": chat_id, "text": text}
        if reply_to_message_id is not None:
            params["reply_to_message_id"] = reply_to_message_id
        return self._call("sendMessage", params)

    def set_my_commands(self, commands: list[dict[str, str]]) -> bool:
        """Register the command menu shown when a user types '/'."""
        result = self._call("setMyCommands", {"commands": commands})
        return bool(result)

    def get_my_commands(self) -> list[dict[str, str]]:
        result = self._call("getMyCommands", {})
        return result or []
