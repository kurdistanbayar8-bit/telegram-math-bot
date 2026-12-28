from typing import Any

from mathbot.bot import MathBot
from mathbot.query import WELCOME_TEXT


class FakeGateway:
    def __init__(self, batches: list[list[dict[str, Any]]] | None = None):
        self.batches = list(batches or [])
        self.sent: list[dict[str, Any]] = []
        self.poll_calls: list[tuple[int | None, int]] = []

    def get_updates(self, offset: int | None = None, timeout: int = 0) -> list[dict[str, Any]]:
        self.poll_calls.append((offset, timeout))
        return self.batches.pop(0) if self.batches else []

    def send_message(
        self, chat_id: int | str, text: str, reply_to_message_id: int | None = None
    ) -> dict[str, Any]:
        self.sent.append(
            {"chat_id": chat_id, "text": text, "reply_to_message_id": reply_to_message_id}
        )
        return {"message_id": len(self.sent)}


def make_update(
    update_id: int,
    text: str,
    *,
    chat_id: int = 123,
    chat_type: str = "private",
    is_bot: bool = False,
    message_id: int | None = None,
) -> dict[str, Any]:
    return {
        "update_id": update_id,
        "message": {
            "message_id": message_id if message_id is not None else update_id * 10,
            "from": {"id": 99, "is_bot": is_bot, "first_name": "Tester"},
            "chat": {"id": chat_id, "type": chat_type},
            "date": 0,
            "text": text,
        },
    }


def test_replies_to_math_and_advances_offset() -> None:
    gateway = FakeGateway([[make_update(100, "1+1"), make_update(101, "/start")]])
    bot = MathBot(gateway)

    assert bot.poll_once(timeout=0) == 2
    assert [reply["text"] for reply in gateway.sent] == ["1+1 = 2", WELCOME_TEXT]
    assert gateway.sent[0] == {"chat_id": 123, "text": "1+1 = 2", "reply_to_message_id": 1000}
    assert gateway.poll_calls == [(None, 0)]
    assert bot.offset == 102

    bot.poll_once(timeout=0)
    assert gateway.poll_calls[-1] == (102, 0)


def test_ignores_bots_channels_non_text_and_group_chatter() -> None:
    updates: list[dict[str, Any]] = [
        make_update(1, "1+1", is_bot=True),
        {"update_id": 2, "channel_post": {"message_id": 1, "chat": {"id": -1}, "text": "2+2"}},
        {
            "update_id": 3,
            "message": {
                "message_id": 5,
                "from": {"id": 1, "is_bot": False},
                "chat": {"id": 123, "type": "private"},
                "date": 0,
                "sticker": {"file_id": "abc"},
            },
        },
        make_update(4, "hello everyone", chat_id=-555, chat_type="group"),
        make_update(5, "What is 6*7?", chat_id=-555, chat_type="group"),
    ]
    gateway = FakeGateway([updates])
    bot = MathBot(gateway)

    assert bot.poll_once(timeout=0) == 1
    assert gateway.sent == [{"chat_id": -555, "text": "6*7 = 42", "reply_to_message_id": 50}]
    assert bot.offset == 6
