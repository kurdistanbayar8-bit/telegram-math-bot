"""Telegram math & chat bot: answers arithmetic, commands and small talk."""

from .bot import UNKNOWN_COMMAND_TEXT, MathBot, build_reply
from .calculator import CalculationError, evaluate, format_number, normalize_expression
from .chatter import chat_reply
from .commands import COMMANDS, GITHUB_URL, VERSION, command_menu, handle_command
from .extras import ExtraMathError, convert_units, is_prime, prime_factors
from .query import HELP_TEXT, WELCOME_TEXT, MathReply, solve_question
from .telegram_client import TelegramApiError, TelegramClient

__all__ = [
    "COMMANDS",
    "CalculationError",
    "ExtraMathError",
    "GITHUB_URL",
    "HELP_TEXT",
    "MathBot",
    "MathReply",
    "TelegramApiError",
    "TelegramClient",
    "UNKNOWN_COMMAND_TEXT",
    "VERSION",
    "WELCOME_TEXT",
    "build_reply",
    "chat_reply",
    "command_menu",
    "convert_units",
    "evaluate",
    "format_number",
    "handle_command",
    "is_prime",
    "normalize_expression",
    "prime_factors",
    "solve_question",
]

__version__ = VERSION
