import math

import pytest

from mathbot.calculator import (
    CalculationError,
    evaluate,
    format_number,
    normalize_expression,
)


def result(expression: str) -> str:
    return format_number(evaluate(expression))


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("1+1", "2"),
        ("2 + 3 * 4", "14"),
        ("(2 + 3) * 4", "20"),
        ("10 / 4", "2.5"),
        ("7 // 2", "3"),
        ("10 % 3", "1"),
        ("2^10", "1024"),
        ("2**10", "1024"),
        ("sqrt(16) + 1", "5"),
        ("factorial(5)", "120"),
        ("-5 + 2", "-3"),
        ("1 - -2", "3"),
        ("(1 + 2", "error"),
        ("1,000 + 2", "1002"),
        ("6 × 7", "42"),
        ("10 ÷ 4", "2.5"),
        ("9 ** 0.5", "3"),
        ("2 +", "error"),
    ],
)
def test_evaluates_arithmetic(expression: str, expected: str) -> None:
    if expected == "error":
        with pytest.raises(CalculationError):
            evaluate(expression)
    else:
        assert result(expression) == expected


def test_floating_point_noise_is_hidden() -> None:
    assert result("0.1 + 0.2") == "0.3"
    assert result("1 / 3") == "0.333333333333"


def test_constants() -> None:
    assert math.isclose(evaluate("2 * pi"), 2 * math.pi)
    assert math.isclose(evaluate("e + 1"), math.e + 1)


def test_normalize_expression() -> None:
    assert normalize_expression("  2 ^ 3 = ?  ") == "2 ** 3"
    assert normalize_expression("1,234,567 + 1") == "1234567 + 1"


@pytest.mark.parametrize(
    "expression",
    [
        "",
        "   ",
        "hello",
        "__import__('os').system('echo hi')",
        "open('/etc/passwd')",
        "x + 1",
        "True + 1",
        "1/0",
        "5 % 0",
        "sqrt(-1)",
        "log(0)",
        "factorial(200)",
        "factorial(2.5)",
        "2 ** 10000",
        "10 ** 400",
        "(-8) ** (1/3)",
        "abs()",
        "1 + " * 150,
    ],
)
def test_rejects_unsafe_or_invalid_input(expression: str) -> None:
    with pytest.raises(CalculationError):
        evaluate(expression)
