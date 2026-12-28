"""Turn a Telegram message into a helpful math reply."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .calculator import (
    CalculationError,
    ExpressionSyntaxError,
    evaluate,
    format_number,
    normalize_expression,
)

WELCOME_TEXT = (
    "Hi! I'm a math bot that also likes to chat.\n"
    "Send me a sum like 1+1 and I'll answer with the result, or just say hello.\n"
    "Type /commands to see everything I can do."
)
HELP_TEXT = (
    "Send me arithmetic and I'll solve it, for example:\n"
    "• 1+1\n"
    "• 2 * (3 + 4)\n"
    "• 144 / 12\n"
    "• sqrt(16) + 2^3\n"
    "I support + - * / // % ^, parentheses, sqrt, abs, round, floor, ceil, "
    "sin, cos, tan, log, log10, factorial, pi, e and tau.\n"
    "Type /commands for the full command list (/convert, /prime, /joke, /dice and more)."
)

_QUESTION_PREFIX = re.compile(
    r"^(?:(?:can|could|would)\s+you\s+(?:please\s+)?)?"
    r"(?:please\s+)?"
    r"(?:help\s+me\s+)?"
    r"(?:what(?:'s|\s+is)|whats|how\s+much\s+is|calculate|calc|compute|solve|evaluate|work\s+out)"
    r"\b[\s:]*",
    re.IGNORECASE,
)
_HAS_NUMBER = re.compile(r"\d")
_OPERATOR_OR_CALL = re.compile(r"[+\-*/%]|[a-zA-Z][a-zA-Z0-9_]*\s*\(")
_EXPRESSION_CANDIDATE = re.compile(
    r"[-+]?(?:[0-9(]|[a-zA-Z][a-zA-Z0-9_]*\s*\()[0-9a-zA-Z_+\-*/().%\s]*[0-9a-zA-Z_)]"
)


@dataclass(frozen=True)
class MathReply:
    """A reply to a math question; ``ok`` is False for a failed evaluation."""

    expression: str
    text: str
    ok: bool
    is_math: bool = True


def _looks_like_expression(text: str) -> bool:
    return bool(_HAS_NUMBER.search(text)) and bool(_OPERATOR_OR_CALL.search(text))


def _answer_for(expression: str) -> MathReply:
    try:
        value = evaluate(expression)
        formatted = format_number(value)
    except ExpressionSyntaxError as exc:
        return MathReply(expression, f"Sorry, I couldn't solve {expression}: {exc}.", False, False)
    except CalculationError as exc:
        return MathReply(expression, f"Sorry, I couldn't solve {expression}: {exc}.", False, True)
    return MathReply(expression, f"{expression} = {formatted}", True, True)


def _strip_question_prefix(text: str) -> str:
    stripped = text
    while True:
        match = _QUESTION_PREFIX.match(stripped)
        if match is None or match.end() == 0:
            break
        stripped = stripped[match.end():].lstrip()
    return stripped.rstrip("=?").strip()


def solve_question(text: str) -> MathReply | None:
    """Return a math reply for the first solvable expression found in ``text``."""
    if not text or not text.strip():
        return None
    normalized = normalize_expression(text)
    if not normalized:
        return None

    direct = _strip_question_prefix(normalized)
    ordered: list[str] = []
    if _looks_like_expression(direct):
        ordered.append(direct)

    raw_matches = {
        match.group(0).strip() for match in _EXPRESSION_CANDIDATE.finditer(normalized)
    }
    for match in sorted(raw_matches, key=len, reverse=True):
        if match in ordered:
            continue
        # Prefer whole match; fall back to shorter prefixes for trailing chatter.
        variants = [match]
        cursor = match.rfind(" ")
        while cursor > 0:
            variants.append(match[:cursor].strip())
            cursor = match.rfind(" ", 0, cursor)
        for variant in variants:
            if variant and variant not in ordered and _looks_like_expression(variant):
                ordered.append(variant)

    arithmetic_failure: MathReply | None = None
    for candidate in ordered:
        reply = _answer_for(candidate)
        if reply.ok:
            return reply
        if arithmetic_failure is None and reply.is_math:
            arithmetic_failure = reply
    return arithmetic_failure
