"""Safe arithmetic evaluation for chat messages.

Expressions are parsed with :mod:`ast` and evaluated against a strict whitelist
of nodes, operators and functions. User input is never passed to ``eval``.
"""
from __future__ import annotations

import ast
import math
import operator
import re
from typing import Callable

MAX_EXPRESSION_LENGTH = 200
MAX_NODES = 200
MAX_EXPONENT = 1_000
MAX_RESULT_DIGITS = 300  # roughly 1e300
MAX_FACTORIAL_INPUT = 170


class CalculationError(ValueError):
    """Raised when an expression is empty, malformed, or not safe to compute."""


class ExpressionSyntaxError(CalculationError):
    """Raised when the text is not a math expression at all (as opposed to a math error)."""


_TRANSLATION_TABLE = str.maketrans(
    {
        "\u00d7": "*",  # ×
        "\u00f7": "/",  # ÷
        "\u2212": "-",  # −
        "\u2013": "-",  # –
        "\u2014": "-",  # —
        "^": "**",
    }
)
_THOUSANDS_SEPARATOR = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")


def normalize_expression(raw: str) -> str:
    """Normalise chat formatting: × ÷ ^, thousands separators, trailing ``=`` / ``?``."""
    text = raw.translate(_TRANSLATION_TABLE)
    text = _THOUSANDS_SEPARATOR.sub("", text).strip()
    while text.endswith(("=", "?")):
        text = text[:-1].rstrip()
    return text


_BINARY_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_CONSTANTS: dict[str, float] = {"pi": math.pi, "e": math.e, "tau": math.tau}


def _factorial(value: float) -> float:
    if not float(value).is_integer() or value < 0:
        raise CalculationError("factorial() expects a non-negative whole number")
    if value > MAX_FACTORIAL_INPUT:
        raise CalculationError(f"factorial() input must be {MAX_FACTORIAL_INPUT} or less")
    return math.factorial(int(value))


_FUNCTIONS: dict[str, Callable[..., float]] = {
    "sqrt": math.sqrt,
    "abs": abs,
    "round": round,
    "floor": math.floor,
    "ceil": math.ceil,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "factorial": _factorial,
}


def evaluate(expression: str) -> float | int:
    """Evaluate a single arithmetic expression safely."""
    normalized = normalize_expression(expression)
    if not normalized:
        raise ExpressionSyntaxError("the expression is empty")
    if len(normalized) > MAX_EXPRESSION_LENGTH:
        raise ExpressionSyntaxError("the expression is too long")
    try:
        tree = ast.parse(normalized, mode="eval")
    except SyntaxError as exc:
        raise ExpressionSyntaxError("that is not a valid math expression") from exc
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise ExpressionSyntaxError("the expression is too complex")
    value = _eval_node(tree.body)
    if isinstance(value, float) and not math.isfinite(value):
        raise CalculationError("the result is not a finite number")
    return value


def _eval_node(node: ast.AST) -> float | int:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ExpressionSyntaxError("only plain numbers are allowed")
        return node.value

    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        op_func = _BINARY_OPERATORS.get(op_type)
        if op_func is None:
            raise ExpressionSyntaxError("that operator is not supported")
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if op_type is ast.Pow:
            _check_power(left, right)
        try:
            return op_func(left, right)
        except ZeroDivisionError as exc:
            raise CalculationError("division by zero is not defined") from exc
        except OverflowError as exc:
            raise CalculationError("the result is too large to compute") from exc

    if isinstance(node, ast.UnaryOp):
        op_func = _UNARY_OPERATORS.get(type(node.op))
        if op_func is None:
            raise ExpressionSyntaxError("that operator is not supported")
        return op_func(_eval_node(node.operand))

    if isinstance(node, ast.Name):
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise ExpressionSyntaxError(f"unknown name '{node.id}'")

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            raise ExpressionSyntaxError("that function is not supported")
        if node.keywords:
            raise ExpressionSyntaxError("keyword arguments are not supported")
        args = [_eval_node(arg) for arg in node.args]
        if not args:
            raise ExpressionSyntaxError(f"{node.func.id}() needs at least one argument")
        try:
            return _FUNCTIONS[node.func.id](*args)
        except (TypeError, ValueError) as exc:
            raise CalculationError(f"{node.func.id}() received an invalid input") from exc
        except OverflowError as exc:
            raise CalculationError("the result is too large to compute") from exc

    raise ExpressionSyntaxError("only numbers and arithmetic operators are supported")


def _check_power(base: float, exponent: float) -> None:
    if abs(exponent) > MAX_EXPONENT:
        raise CalculationError(f"exponents are limited to {MAX_EXPONENT}")
    if base < 0 and not float(exponent).is_integer():
        raise CalculationError("a negative number cannot be raised to a fractional power")
    if abs(base) > 1 and exponent > 0:
        if exponent * math.log10(abs(base)) > MAX_RESULT_DIGITS:
            raise CalculationError("the result is too large to compute")


def format_number(value: float | int) -> str:
    """Render a computed value without floating point noise."""
    if isinstance(value, int):
        return str(value)
    if not math.isfinite(value):
        raise CalculationError("the result is not a finite number")
    if value.is_integer() and abs(value) < 1e16:
        return str(int(value))
    return f"{value:.12g}"
