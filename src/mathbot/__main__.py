"""CLI entry point: ``python -m mathbot``."""
from __future__ import annotations

import argparse
import logging
import os
import sys

from .bot import MathBot
from .commands import command_menu
from .telegram_client import DEFAULT_API_BASE, TelegramApiError, TelegramClient


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="mathbot",
        description="Telegram bot that solves arithmetic questions sent to it.",
    )
    parser.add_argument(
        "--api-base",
        default=os.environ.get("TELEGRAM_API_BASE", DEFAULT_API_BASE),
        help="Telegram Bot API base URL (override for local testing).",
    )
    parser.add_argument(
        "--poll-timeout",
        type=int,
        default=25,
        help="Long-poll timeout in seconds (default: 25).",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Process one batch of pending updates and exit (smoke tests, cron).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the bot token with getMe and exit.",
    )
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Register the slash-command menu with Telegram (setMyCommands) and exit.",
    )
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token.strip():
        print(
            "TELEGRAM_BOT_TOKEN is not set. Export the token from @BotFather, then rerun.",
            file=sys.stderr,
        )
        return 2

    client = TelegramClient(token, api_base=args.api_base)
    try:
        if args.check:
            me = client.get_me()
            print(f"Connected as @{me.get('username')} (id={me.get('id')})")
            return 0
        if args.setup:
            menu = command_menu()
            client.set_my_commands(menu)
            print(f"Registered {len(menu)} commands as the bot menu.")
            return 0
        me = client.get_me()
        if args.once:
            bot = MathBot(client, poll_timeout=args.poll_timeout, bot_username=me.get("username"))
            handled = bot.poll_once(timeout=0)
            print(f"Handled {handled} update(s).")
            return 0
        print(f"@{me.get('username')} is listening for math questions. Press Ctrl+C to stop.")
        MathBot(
            client, poll_timeout=args.poll_timeout, bot_username=me.get("username")
        ).run_forever()
        return 0
    except KeyboardInterrupt:
        print("Stopped.")
        return 0
    except TelegramApiError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
