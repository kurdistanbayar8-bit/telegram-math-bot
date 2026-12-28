from datetime import datetime, timezone

import pytest

from mathbot.bot import UNKNOWN_COMMAND_TEXT, build_reply
from mathbot.commands import COMMANDS, GITHUB_URL, VERSION, command_menu, handle_command
from mathbot.commands import parse_command


def run(text: str) -> str:
    reply = handle_command(text, chat_id=42, chat_type="private", user_name="Ritik")
    assert reply is not None, text
    return reply


def test_registry_lists_commands_without_duplicates() -> None:
    assert len(COMMANDS) >= 24
    names = list(COMMANDS)
    assert len(names) == len(set(names))
    menu = command_menu()
    assert len(menu) == len(COMMANDS)
    for entry in menu:
        assert set(entry) == {"command", "description"}
        assert len(entry["description"]) <= 256
        assert entry["command"] in COMMANDS


def test_parse_command_handles_bot_targets() -> None:
    assert parse_command("/start") == ("start", "", "")
    assert parse_command("/calc@Idiidid_ididii_bot 2+2") == ("calc", "idiidid_ididii_bot", "2+2")
    assert parse_command("not a command") is None
    assert parse_command("/") is None


@pytest.mark.parametrize(
    ("text", "contains"),
    [
        ("/calc 2*(3+4)", "2*(3+4) = 14"),
        ("/prime 97", "97 is prime"),
        ("/prime 100", "100 is not prime"),
        ("/prime 1", "not prime"),
        ("/factor 360", "360 = 2^3 × 3^2 × 5"),
        ("/factor 97", "97 is prime"),
        ("/quad 1 -3 2", "Roots: 2, 1"),
        ("/quad 1 0 -4", "two real roots"),
        ("/quad 1 2 5", "two complex roots"),
        ("/percent 15 of 200", "15% of 200 = 30"),
        ("/convert 5 km to mi", "km = 3.106856 mi"),
        ("/convert 100 c to f", "100 c = 212 f"),
        ("/convert 1 gb to mb", "1 gb = 1024 mb"),
        ("/base 255 10 16", "255 (base 10) = ff (base 16)"),
        ("/base 1010 2 10", "1010 (base 2) = 10 (base 10)"),
        ("/stats 2 4 4 4 5 5 7 9", "mean: 5"),
        ("/stats 1 2 3", "median: 2"),
        ("/bmi 70 175", "BMI: 22.9 (normal)"),
        ("/interest 1000 10 2", "simple: 200"),
        ("/dice 3 6", "total"),
        ("/random 5 5", "🎲 5"),
        ("/echo hello world", "hello world"),
        ("/id", "chat_id: 42"),
        ("/changelog", "v2.0.0"),
        ("/about", f"v{VERSION}"),
        ("/github", GITHUB_URL),
        ("/commands", "/convert — Convert units"),
        ("/help", "Type /commands"),
    ],
)
def test_commands_answer(text: str, contains: str) -> None:
    assert contains in run(text)


@pytest.mark.parametrize(
    ("text", "contains"),
    [
        ("/calc", "Usage: /calc"),
        ("/prime", "Usage: /prime"),
        ("/prime abc", "Usage: /prime"),
        ("/factor 0", "positive whole number"),
        ("/quad 1 2", "Usage: /quad"),
        ("/quad 0 1 1", "cannot be 0"),
        ("/percent 15", "Usage: /percent"),
        ("/convert 5 km", "Usage: /convert"),
        ("/convert 5 km to zzz", "cannot convert"),
        ("/base 1010 2 10", "1010 (base 2) = 10 (base 10)"),
        ("/base zz 10 2", "not a valid base-10 number"),
        ("/base 1010 1 10", "between 2 and 36"),
        ("/stats", "Usage: /stats"),
        ("/stats a b", "send numbers only"),
        ("/bmi 70", "Usage: /bmi"),
        ("/bmi 0 175", "must be positive"),
        ("/interest 1 2", "Usage: /interest"),
        ("/dice 0", "roll between 1 and 50"),
        ("/random 1", "Usage: /random"),
        ("/echo", "Usage: /echo"),
    ],
)
def test_command_errors_are_helpful(text: str, contains: str) -> None:
    assert contains in run(text)


def test_coin_is_heads_or_tails() -> None:
    assert run("/coin") in {"🪙 Heads", "🪙 Tails"}


def test_time_and_date_use_utc_and_ist() -> None:
    moment = datetime(2026, 12, 28, 21, 0, 0, tzinfo=timezone.utc)
    assert handle_command("/time", now=moment) == "🕒 UTC 21:00:00  |  IST 02:30:00"
    assert handle_command("/date", now=moment) == "📅 UTC 2026-12-28  |  IST 2026-12-29"


def test_routing_rules_and_unknown_commands() -> None:
    assert build_reply("/unknown", "private") == UNKNOWN_COMMAND_TEXT
    assert build_reply("/unknown", "group") is None
    # A command addressed to a different bot is ignored in groups.
    assert build_reply("/calc@other_bot 1+1", "group", bot_username="idiidid_ididii_bot") is None
    assert (
        build_reply("/calc@Idiidid_ididii_bot 1+1", "group", bot_username="Idiidid_ididii_bot")
        == "1+1 = 2"
    )


def test_group_mentions_trigger_chatter_but_math_still_wins() -> None:
    assert build_reply("1+1", "group", bot_username="idi_bot") == "1+1 = 2"
    mentioned = build_reply("@Idiidid_ididii_bot hello", "group", bot_username="Idiidid_ididii_bot", user_name="Ritik")
    assert mentioned is not None and "Ritik" in mentioned
    assert build_reply("just chatting", "group", bot_username="Idiidid_ididii_bot") is None
