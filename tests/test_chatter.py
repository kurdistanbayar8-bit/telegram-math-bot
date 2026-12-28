import random

import pytest

from mathbot.chatter import JOKES, QUOTES, chat_reply


@pytest.mark.parametrize(
    "message",
    ["hello", "good morning", "how are you?", "thanks!", "bye", "hi"],
)
def test_greetings_and_small_talk_use_the_name(message: str) -> None:
    reply = chat_reply(message, user_name="Ritik", rng=random.Random(1))
    assert reply is not None and "Ritik" in reply


@pytest.mark.parametrize(
    ("message", "fragment"),
    [
        ("who are you?", "calculator"),
        ("what's your name", "Telegram Math Bot"),
        ("what time is it", "/time"),
        ("what's the date", "/date"),
        ("tell me a joke", "/joke"),
        ("how do you work", "AST"),
    ],
)
def test_topic_questions_point_to_the_right_place(message: str, fragment: str) -> None:
    reply = chat_reply(message, rng=random.Random(2))
    assert reply is not None and fragment in reply


def test_coin_rule_uses_rng() -> None:
    reply = chat_reply("flip a coin", rng=random.Random(3))
    assert reply in {"🪙 Heads", "🪙 Tails"}


def test_unknown_chatter_returns_none() -> None:
    assert chat_reply("qwertyuiop") is None
    assert chat_reply("") is None
    assert chat_reply("   ") is None


def test_jokes_and_quotes_are_varied() -> None:
    assert len(set(JOKES)) == len(JOKES) >= 5
    assert len(set(QUOTES)) == len(QUOTES) >= 4
