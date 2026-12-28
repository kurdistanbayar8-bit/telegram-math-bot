"""Telegram update loop for the math bot."""
from __future__ import annotations

import logging
import re
import time
from typing import Any, Protocol

from .chatter import chat_reply
from .commands import handle_command
from .query import HELP_TEXT, solve_question

logger = logging.getLogger(__name__)


class TelegramGateway(Protocol):
    """The subset of the Telegram client the bot needs (easy to fake in tests)."""

    def get_updates(self, offset: int | None = None, timeout: int = 0) -> list[dict[str, Any]]: ...

    def send_message(
        self, chat_id: int | str, text: str, reply_to_message_id: int | None = None
    ) -> dict[str, Any]: ...


UNKNOWN_COMMAND_TEXT = "I don't know that command yet. Type /commands to see everything I can do."


def build_reply(
    text: str,
    chat_type: str = "private",
    *,
    user_name: str = "",
    bot_username: str | None = None,
) -> str | None:
    """Decide what to answer for an incoming message, or ``None`` to stay quiet.

    Order: slash commands -> arithmetic -> friendly chatter (private chats and
    explicit @mentions in groups).
    """
    stripped = (text or "").strip()
    if not stripped:
        return None
    if stripped.startswith("/"):
        command_reply = handle_command(
            stripped,
            chat_type=chat_type,
            user_name=user_name,
            bot_username=bot_username,
        )
        if command_reply is not None:
            return command_reply
        return UNKNOWN_COMMAND_TEXT if chat_type == "private" else None
    reply = solve_question(stripped)
    if reply is not None:
        return reply.text
    if chat_type == "private":
        return chat_reply(stripped, user_name=user_name) or HELP_TEXT
    username = (bot_username or "").lower()
    if username:
        decreasing = re.compile(r"@" + re.escape(username) + r"\b", re.IGNORECASE)
        if decreasing.search(stripped):
            mention_text = decreasing.sub("", stripped, count=1).strip()
            return chat_reply(mention_text, user_name=user_name) or HELP_TEXT
    return None


class MathBot:
    """Long-polls Telegram updates and replies to arithmetic questions."""

    def __init__(
        self,
        gateway: TelegramGateway,
        *,
        poll_timeout: int = 25,
        max_backoff: int = 60,
        bot_username: str | None = None,
    ):
        self._gateway = gateway
        self._poll_timeout = poll_timeout
        self._max_backoff = max_backoff
        self._bot_username = bot_username
        self._offset: int | None = None

    @property
    def offset(self) -> int | None:
        return self._offset

    def poll_once(self, *, timeout: int | None = None) -> int:
        """Fetch one batch of updates, reply to each relevant message, return handled count."""
        updates = self._gateway.get_updates(
            offset=self._offset,
            timeout=self._poll_timeout if timeout is None else timeout,
        )
        handled = 0
        for update in updates:
            update_id = update.get("update_id")
            if isinstance(update_id, int):
                self._offset = update_id + 1
            if self._handle_update(update):
                handled += 1
        return handled

    def _handle_update(self, update: dict[str, Any]) -> bool:
        message = update.get("message")
        if not isinstance(message, dict):
            return False
        sender = message.get("from")
        if isinstance(sender, dict) and sender.get("is_bot"):
            return False
        text = message.get("text")
        chat = message.get("chat")
        if not isinstance(text, str) or not isinstance(chat, dict) or chat.get("id") is None:
            return False
        sender_name = ""
        if isinstance(sender, dict):
            sender_name = str(sender.get("first_name") or sender.get("username") or "")
        reply = build_reply(
            text,
            str(chat.get("type", "unknown")),
            user_name=sender_name,
            bot_username=self._bot_username,
        )
        if reply is None:
            return False
        message_id = message.get("message_id")
        self._gateway.send_message(
            chat["id"], reply, reply_to_message_id=message_id if isinstance(message_id, int) else None
        )
        logger.info("Replied in chat %s: %s", chat["id"], reply)
        return True

    def run_forever(self) -> None:
        failures = 0
        while True:
            try:
                self.poll_once()
                failures = 0
            except KeyboardInterrupt:
                raise
            except Exception as exc:  # noqa: BLE001 - keep polling through API/network hiccups
                failures += 1
                delay = min(self._max_backoff, 2 ** min(failures, 6))
                logger.warning("Telegram polling failed (%s). Retrying in %ss.", exc, delay)
                time.sleep(delay)
