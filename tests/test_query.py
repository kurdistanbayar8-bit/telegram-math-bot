import pytest

from mathbot.bot import build_reply
from mathbot.query import HELP_TEXT, WELCOME_TEXT, solve_question


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("1+1", "1+1 = 2"),
        ("What is 1+1?", "1+1 = 2"),
        ("whats 10 - 3", "10 - 3 = 7"),
        ("Can you solve 12/4?", "12/4 = 3"),
        ("calc 2*(3+4)", "2*(3+4) = 14"),
        ("calculate 6 × 7", "6 * 7 = 42"),
        ("please compute 100 / 8", "100 / 8 = 12.5"),
        ("How much is 9 + 10?", "9 + 10 = 19"),
        ("square root: sqrt(81)", "sqrt(81) = 9"),
        ("What is 144 / 12 = ?", "144 / 12 = 12"),
        ("My total is 20 + 5 dollars", "20 + 5 = 25"),
    ],
)
def test_answers_math_questions_in_text(message: str, expected: str) -> None:
    reply = solve_question(message)
    assert reply is not None
    assert reply.ok
    assert reply.text == expected


@pytest.mark.parametrize("message", ["", "   ", "hello there", "<script>alert(1)</script>", "I have 2 apples"])
def test_ignores_non_math_text(message: str) -> None:
    assert solve_question(message) is None


def test_reports_math_errors() -> None:
    division = solve_question("What is 1/0?")
    assert division is not None and not division.ok
    assert "division by zero" in division.text

    huge = solve_question("2**10000")
    assert huge is not None and not huge.ok
    assert "too large" in huge.text or "limited" in huge.text


def test_commands_and_chat_rules() -> None:
    assert build_reply("/start", "private") == WELCOME_TEXT
    assert build_reply("/help@Idiidid_ididii_bot", "group") == HELP_TEXT
    # Private-chat small talk now gets a friendly reply instead of a help dump.
    hello = build_reply("hello", "private")
    assert hello is not None and "friend" in hello
    assert build_reply("hello", "group") is None
    assert build_reply("1+1", "group") == "1+1 = 2"
    assert build_reply("What is 2 + 2?", "supergroup") == "2 + 2 = 4"
