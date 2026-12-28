"""Single-file, cron-friendly Telegram math poller.

Self-contained (standard library only) so it can also be dropped into a
scheduled-task workspace where the ``mathbot`` package is not installed.

Usage:
    TELEGRAM_BOT_TOKEN=... python3 poll_once.py

It fetches pending updates once and answers every math question, then exits.
If another process is already polling (HTTP 409) it exits quietly with code 0,
so it can safely run alongside a long-polling bot instance.

Environment:
    TELEGRAM_BOT_TOKEN  required, token from @BotFather
    TELEGRAM_API_BASE   optional, defaults to https://api.telegram.org
    MATHBOT_STATE       optional, defaults to /workspace/mathbot_state.json
"""
from __future__ import annotations

import ast
import json
import math
import operator
import os
import re
import sys
import urllib.error
import urllib.request

API_BASE = os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org").rstrip("/")
STATE_PATH = os.environ.get("MATHBOT_STATE", "/workspace/mathbot_state.json")

WELCOME = (
    "Hi! I'm a math bot. Send me a sum like 1+1 and I'll answer with the result.\n"
    "Send /help to see what I can calculate."
)
HELP = (
    "Send me arithmetic and I'll solve it, for example:\n"
    "• 1+1\n"
    "• 2 * (3 + 4)\n"
    "• 144 / 12\n"
    "• sqrt(16) + 2^3\n"
    "I support + - * / // % ^, parentheses, sqrt, abs, round, floor, ceil, "
    "sin, cos, tan, log, log10, factorial, pi, e and tau."
)

MAX_LEN = 200
MAX_NODES = 200
MAX_EXPONENT = 1000
MAX_DIGITS = 300
MAX_FACT = 170

_TRANSLATE = str.maketrans({"×": "*", "÷": "/", "−": "-", "–": "-", "—": "-", "^": "**"})
_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_BIN = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UN = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_CONST = {"pi": math.pi, "e": math.e, "tau": math.tau}


def _fact(value: float) -> float:
    if not float(value).is_integer() or value < 0 or value > MAX_FACT:
        raise ValueError("factorial() input is out of range")
    return math.factorial(int(value))


_FUNCS = {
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
    "factorial": _fact,
}


class MathsError(ValueError):
    """Not a math expression (never reply to chat text)."""


class MathError(ValueError):
    """Valid math that could not be computed (division by zero, too large)."""


def normalize(raw: str) -> str:
    text = raw.translate(_TRANSLATE)
    text = _THOUSANDS.sub("", text).strip()
    while text.endswith(("=", "?")):
        text = text[:-1].rstrip()
    return text


def _check_power(base: float, exp: float) -> None:
    if abs(exp) > MAX_EXPONENT:
        raise MathError(f"exponents are limited to {MAX_EXPONENT}")
    if base < 0 and not float(exp).is_integer():
        raise MathError("a negative number cannot be raised to a fractional power")
    if abs(base) > 1 and exp > 0 and exp * math.log10(abs(base)) > MAX_DIGITS:
        raise MathError("the result is too large to compute")


def _eval(node: ast.AST) -> float | int:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise MathsError("only plain numbers are allowed")
        return node.value
    if isinstance(node, ast.BinOp):
        func = _BIN.get(type(node.op))
        if func is None:
            raise MathsError("that operator is not supported")
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow):
            _check_power(left, right)
        try:
            return func(left, right)
        except ZeroDivisionError as exc:
            raise MathError("division by zero is not defined") from exc
        except OverflowError as exc:
            raise MathError("the result is too large to compute") from exc
    if isinstance(node, ast.UnaryOp):
        func = _UN.get(type(node.op))
        if func is None:
            raise MathsError("that operator is not supported")
        return func(_eval(node.operand))
    if isinstance(node, ast.Name):
        if node.id in _CONST:
            return _CONST[node.id]
        raise MathsError(f"unknown name '{node.id}'")
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCS or node.keywords:
            raise MathsError("that function is not supported")
        args = [_eval(arg) for arg in node.args]
        if not args:
            raise MathsError(f"{node.func.id}() needs at least one argument")
        try:
            return _FUNCS[node.func.id](*args)
        except (TypeError, ValueError) as exc:
            raise MathsError(f"{node.func.id}() received an invalid input") from exc
        except OverflowError as exc:
            raise MathError("the result is too large to compute") from exc
    raise MathsError("only numbers and arithmetic operators are supported")


def evaluate(expr: str) -> float | int:
    norm = normalize(expr)
    if not norm:
        raise MathsError("the expression is empty")
    if len(norm) > MAX_LEN:
        raise MathsError("the expression is too long")
    try:
        tree = ast.parse(norm, mode="eval")
    except SyntaxError as exc:
        raise MathsError("that is not a valid math expression") from exc
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise MathsError("the expression is too complex")
    value = _eval(tree.body)
    if isinstance(value, float) and not math.isfinite(value):
        raise MathError("the result is not a finite number")
    return value


def format_number(value: float | int) -> str:
    if isinstance(value, int):
        return str(value)
    if value.is_integer() and abs(value) < 1e16:
        return str(int(value))
    return f"{value:.12g}"


_PREFIX = re.compile(
    r"^(?:(?:can|could|would)\s+you\s+(?:please\s+)?)?(?:please\s+)?(?:help\s+me\s+)?"
    r"(?:what(?:'s|\s+is)|whats|how\s+much\s+is|calculate|calc|compute|solve|evaluate|work\s+out)\b[\s:]*",
    re.IGNORECASE,
)
_HAS_NUM = re.compile(r"\d")
_OP_OR_CALL = re.compile(r"[+\-*/%]|[a-zA-Z][a-zA-Z0-9_]*\s*\(")
_CANDIDATE = re.compile(
    r"[-+]?(?:[0-9(]|[a-zA-Z][a-zA-Z0-9_]*\s*\()[0-9a-zA-Z_+\-*/().%\s]*[0-9a-zA-Z_)]"
)


def _looks_like_expr(text: str) -> bool:
    return bool(_HAS_NUM.search(text)) and bool(_OP_OR_CALL.search(text))


def _strip_prefix(text: str) -> str:
    out = text
    while True:
        m = _PREFIX.match(out)
        if m is None or m.end() == 0:
            break
        out = out[m.end():].lstrip()
    return out.rstrip("=?").strip()


def _answer(expr: str) -> tuple[str, bool, bool]:
    try:
        value = evaluate(expr)
    except MathsError as exc:
        return f"Sorry, I couldn't solve {expr}: {exc}.", False, False
    except MathError as exc:
        return f"Sorry, I couldn't solve {expr}: {exc}.", False, True
    return f"{expr} = {format_number(value)}", True, True


def solve(text: str) -> str | None:
    if not text or not text.strip():
        return None
    norm = normalize(text)
    if not norm:
        return None
    ordered: list[str] = []
    direct = _strip_prefix(norm)
    if _looks_like_expr(direct):
        ordered.append(direct)
    for match in sorted({m.group(0).strip() for m in _CANDIDATE.finditer(norm)}, key=len, reverse=True):
        variants = [match]
        cursor = match.rfind(" ")
        while cursor > 0:
            variants.append(match[:cursor].strip())
            cursor = match.rfind(" ", 0, cursor)
        for variant in variants:
            if variant and variant not in ordered and _looks_like_expr(variant):
                ordered.append(variant)
    failure: str | None = None
    for candidate in ordered:
        reply, ok, is_math = _answer(candidate)
        if ok:
            return reply
        if failure is None and is_math:
            failure = reply
    return failure


def build_reply(text: str, chat_type: str = "private") -> str | None:
    reply = solve(text)
    if reply is not None:
        return reply
    stripped = (text or "").strip()
    command = stripped.split(maxsplit=1)[0].split("@", 1)[0].lower() if stripped else ""
    if command == "/start":
        return WELCOME
    if command == "/help":
        return HELP
    if chat_type == "private":
        return HELP
    return None


def call(method: str, params: dict) -> object:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print("TELEGRAM_BOT_TOKEN is not set", file=sys.stderr)
        raise SystemExit(2)
    url = f"{API_BASE}/bot{token}/{method}"
    data = json.dumps(params).encode()
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=35) as response:
        payload = json.loads(response.read().decode())
    if not payload.get("ok"):
        raise urllib.error.HTTPError(url, 500, str(payload.get("description")), {}, None)
    return payload.get("result")


def load_offset() -> int | None:
    try:
        with open(STATE_PATH, encoding="utf-8") as fh:
            offset = json.load(fh).get("offset")
        return offset if isinstance(offset, int) else None
    except (OSError, ValueError):
        return None


def save_offset(offset: int | None) -> None:
    if offset is None:
        return
    try:
        os.makedirs(os.path.dirname(STATE_PATH) or ".", exist_ok=True)
        with open(STATE_PATH, "w", encoding="utf-8") as fh:
            json.dump({"offset": offset}, fh)
    except OSError as exc:
        print(f"could not save offset: {exc}", file=sys.stderr)


def main() -> int:
    params: dict = {"timeout": 0, "limit": 50, "allowed_updates": ["message"]}
    offset = load_offset()
    if offset is not None:
        params["offset"] = offset
    try:
        updates = call("getUpdates", params) or []
    except urllib.error.HTTPError as exc:
        if exc.code == 409:
            print("skip: another poller is active (409)")
            return 0
        print(f"getUpdates failed: {exc}", file=sys.stderr)
        return 1
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"getUpdates network error: {exc}", file=sys.stderr)
        return 1

    answered = 0
    next_offset = offset
    for update in updates:
        if isinstance(update.get("update_id"), int):
            next_offset = update["update_id"] + 1
        message = update.get("message")
        if not isinstance(message, dict):
            continue
        sender = message.get("from")
        if isinstance(sender, dict) and sender.get("is_bot"):
            continue
        text = message.get("text")
        chat = message.get("chat")
        if not isinstance(text, str) or not isinstance(chat, dict) or chat.get("id") is None:
            continue
        reply = build_reply(text, str(chat.get("type", "unknown")))
        if reply is None:
            continue
        send_params = {"chat_id": chat["id"], "text": reply}
        if isinstance(message.get("message_id"), int):
            send_params["reply_to_message_id"] = message["message_id"]
        try:
            call("sendMessage", send_params)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            print(f"sendMessage failed: {exc}", file=sys.stderr)
            continue
        answered += 1
        print(f"Replied in chat {chat['id']}: {reply}")
    save_offset(next_offset)
    print(f"Handled {answered} update(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
