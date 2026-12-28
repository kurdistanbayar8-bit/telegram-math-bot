"""Slash-command registry and dispatcher for the Telegram bot."""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable

from . import chatter, extras
from .calculator import CalculationError, evaluate, format_number
from .extras import ExtraMathError
from .query import HELP_TEXT, WELCOME_TEXT

GITHUB_URL = "https://github.com/kurdistanbayar8-bit/telegram-math-bot"
VERSION = "2.0.0"

IST = timezone(timedelta(hours=5, minutes=30))

CHANGELOG_TEXT = (
    "v2.0.0 — Commands & chatter\n"
    "• 24 slash commands with an in-app menu (/commands)\n"
    "• Friendly small talk in private chats\n"
    "• Prime, factor, quadratic, percent, convert, base, stats, bmi, interest\n"
    "• dice, coin, random, jokes, quotes, time, date\n"
    "v1.0.0 — Safe arithmetic evaluator, /start, /help, long polling"
)


@dataclass
class CommandContext:
    """Everything a command handler needs about one incoming message."""

    text: str
    argument: str
    args: list[str]
    chat_id: int | str | None = None
    chat_type: str = "private"
    user_name: str = ""
    rng: random.Random | None = None
    now: datetime | None = None


@dataclass(frozen=True)
class Command:
    name: str
    description: str
    handler: Callable[[CommandContext], str]
    group: str = "general"


USAGE = {
    "calc": "/calc <expression>  e.g. /calc 2*(3+4)",
    "prime": "/prime <whole number>  e.g. /prime 97",
    "factor": "/factor <positive whole number>  e.g. /factor 360",
    "quad": "/quad <a> <b> <c>  e.g. /quad 1 -3 2",
    "percent": "/percent <percent> of <value>  e.g. /percent 15 of 200",
    "convert": "/convert <value> <from> to <to>  e.g. /convert 5 km to mi",
    "base": "/base <value> <from base> <to base>  e.g. /base 255 10 16",
    "stats": "/stats <number> [more...]  e.g. /stats 2 4 4 4 5 5 7 9",
    "bmi": "/bmi <weight kg> <height cm>  e.g. /bmi 70 175",
    "interest": "/interest <principal> <rate %> <years>  e.g. /interest 10000 7.5 2",
    "dice": "/dice [count] [sides]  e.g. /dice 2 6",
    "random": "/random <low> <high>  e.g. /random 1 100",
    "echo": "/echo <text>",
}


def usage(name: str) -> str:
    return f"Usage: {USAGE[name]}"


def _cmd_start(ctx: CommandContext) -> str:
    return WELCOME_TEXT


def _cmd_help(ctx: CommandContext) -> str:
    return HELP_TEXT


def _cmd_commands(ctx: CommandContext) -> str:
    titles = {
        "chat": "💬 Chat",
        "math": "➗ Math",
        "tools": "🛠 Tools",
        "general": "⚙️ General",
    }
    groups: dict[str, list[Command]] = {}
    for command in COMMANDS.values():
        groups.setdefault(command.group, []).append(command)
    lines = ["Here is everything I can do:"]
    for group in ("chat", "math", "tools", "general"):
        if group not in groups:
            continue
        lines.append("")
        lines.append(titles[group])
        for command in groups[group]:
            lines.append(f"/{command.name} — {command.description}")
    return "\n".join(lines)


def _cmd_calc(ctx: CommandContext) -> str:
    if not ctx.argument:
        return usage("calc")
    try:
        return f"{ctx.argument} = {format_number(evaluate(ctx.argument))}"
    except CalculationError as exc:
        return f"Sorry, I couldn't solve {ctx.argument}: {exc}."


def _cmd_prime(ctx: CommandContext) -> str:
    if len(ctx.args) != 1:
        return usage("prime")
    try:
        number = int(ctx.args[0])
    except ValueError:
        return usage("prime")
    if number < 2:
        return f"{number} is not prime (primes are whole numbers greater than 1)."
    return f"{number} is prime ✅" if extras.is_prime(number) else f"{number} is not prime."


def _cmd_factor(ctx: CommandContext) -> str:
    if len(ctx.args) != 1:
        return usage("factor")
    try:
        number = int(ctx.args[0])
    except ValueError:
        return usage("factor")
    try:
        return extras.factorize_text(number)
    except ExtraMathError as exc:
        return f"Sorry, {exc}."


def _format_root(value: complex | float) -> str:
    if isinstance(value, complex):
        sign = "+" if value.imag >= 0 else "-"
        return f"{value.real:.6g} {sign} {abs(value.imag):.6g}i"
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.6g}"


def _cmd_quad(ctx: CommandContext) -> str:
    if len(ctx.args) != 3:
        return usage("quad")
    try:
        a, b, c = (float(part) for part in ctx.args)
    except ValueError:
        return usage("quad")
    try:
        result = extras.solve_quadratic(a, b, c)
    except ExtraMathError as exc:
        return f"Sorry, {exc}."
    roots = ", ".join(_format_root(root) for root in result.roots)
    return f"Discriminant: {_format_root(result.discriminant)} — {result.kind}\nRoots: {roots}"


def _cmd_percent(ctx: CommandContext) -> str:
    if len(ctx.args) != 3 or ctx.args[1].lower() != "of":
        return usage("percent")
    try:
        percent, value = float(ctx.args[0]), float(ctx.args[2])
    except ValueError:
        return usage("percent")
    return (
        f"{format_number(percent)}% of {format_number(value)} = "
        f"{format_number(extras.percent_of(percent, value))}"
    )


def _cmd_convert(ctx: CommandContext) -> str:
    if len(ctx.args) != 4 or ctx.args[2].lower() != "to":
        return usage("convert")
    try:
        value = float(ctx.args[0])
    except ValueError:
        return usage("convert")
    try:
        result, src, dst = extras.convert_units(value, ctx.args[1], ctx.args[3])
    except ExtraMathError as exc:
        return f"Sorry, {exc}. Try length, mass, temperature, time, data or speed units."
    return f"{format_number(value)} {src} = {format_number(round(result, 6))} {dst}"


def _cmd_base(ctx: CommandContext) -> str:
    if len(ctx.args) != 3:
        return usage("base")
    try:
        from_base, to_base = int(ctx.args[1]), int(ctx.args[2])
    except ValueError:
        return usage("base")
    try:
        converted = extras.convert_base(ctx.args[0], from_base, to_base)
    except ExtraMathError as exc:
        return f"Sorry, {exc}."
    return f"{ctx.args[0]} (base {from_base}) = {converted} (base {to_base})"


def _cmd_stats(ctx: CommandContext) -> str:
    if not ctx.args:
        return usage("stats")
    try:
        summary = extras.summarize_numbers([float(part) for part in ctx.args])
    except (ValueError, ExtraMathError) as exc:
        return f"Sorry, send numbers only. ({exc})"
    return "\n".join(
        [
            f"count: {int(summary['count'])}",
            f"sum: {format_number(summary['sum'])}",
            f"mean: {format_number(round(summary['mean'], 6))}",
            f"median: {format_number(round(summary['median'], 6))}",
            f"min: {format_number(summary['min'])}",
            f"max: {format_number(summary['max'])}",
            f"range: {format_number(summary['range'])}",
            f"stdev: {format_number(round(summary['stdev'], 6))}",
        ]
    )


def _cmd_bmi(ctx: CommandContext) -> str:
    if len(ctx.args) != 2:
        return usage("bmi")
    try:
        weight, height = float(ctx.args[0]), float(ctx.args[1])
    except ValueError:
        return usage("bmi")
    try:
        value, category = extras.bmi(weight, height)
    except ExtraMathError as exc:
        return f"Sorry, {exc}."
    return f"BMI: {value:.1f} ({category})"


def _cmd_interest(ctx: CommandContext) -> str:
    if len(ctx.args) != 3:
        return usage("interest")
    try:
        principal, rate, years = (float(part) for part in ctx.args)
    except ValueError:
        return usage("interest")
    try:
        simple, compound = extras.interest(principal, rate, years)
    except ExtraMathError as exc:
        return f"Sorry, {exc}."
    return (
        f"Interest on {format_number(principal)} at {format_number(rate)}% for "
        f"{format_number(years)}y:\nsimple: {format_number(round(simple, 2))}\n"
        f"compound: {format_number(round(compound, 2))}"
    )


def _cmd_dice(ctx: CommandContext) -> str:
    count, sides = 1, 6
    try:
        if len(ctx.args) >= 1:
            count = int(ctx.args[0])
        if len(ctx.args) >= 2:
            sides = int(ctx.args[1])
        rolls = extras.roll_dice(count, sides, ctx.rng)
    except (ValueError, ExtraMathError) as exc:
        return f"Sorry, {exc}. {usage('dice')}"
    return f"🎲 {', '.join(str(n) for n in rolls)} (total {sum(rolls)})"


def _cmd_coin(ctx: CommandContext) -> str:
    return f"🪙 {extras.flip_coin(ctx.rng)}"


def _cmd_random(ctx: CommandContext) -> str:
    if len(ctx.args) != 2:
        return usage("random")
    try:
        low, high = int(ctx.args[0]), int(ctx.args[1])
    except ValueError:
        return usage("random")
    if low > high:
        low, high = high, low
    chooser = ctx.rng or random.Random()
    return f"🎲 {chooser.randint(low, high)}"


def _cmd_joke(ctx: CommandContext) -> str:
    chooser = ctx.rng or random.Random()
    return chooser.choice(chatter.JOKES)


def _cmd_quote(ctx: CommandContext) -> str:
    chooser = ctx.rng or random.Random()
    return chooser.choice(chatter.QUOTES)


def _cmd_time(ctx: CommandContext) -> str:
    current = ctx.now or datetime.now(timezone.utc)
    utc = current.astimezone(timezone.utc)
    ist = current.astimezone(IST)
    return f"🕒 UTC {utc:%H:%M:%S}  |  IST {ist:%H:%M:%S}"


def _cmd_date(ctx: CommandContext) -> str:
    current = ctx.now or datetime.now(timezone.utc)
    utc = current.astimezone(timezone.utc)
    ist = current.astimezone(IST)
    return f"📅 UTC {utc:%Y-%m-%d}  |  IST {ist:%Y-%m-%d}"


def _cmd_echo(ctx: CommandContext) -> str:
    return ctx.argument or usage("echo")


def _cmd_id(ctx: CommandContext) -> str:
    parts = [f"chat_id: {ctx.chat_id}", f"chat_type: {ctx.chat_type}"]
    if ctx.user_name:
        parts.append(f"user: {ctx.user_name}")
    return "\n".join(parts)


def _cmd_changelog(ctx: CommandContext) -> str:
    return CHANGELOG_TEXT


def _cmd_github(ctx: CommandContext) -> str:
    return f"Source code and releases: {GITHUB_URL}"


def _cmd_about(ctx: CommandContext) -> str:
    return (
        f"Telegram Math Bot v{VERSION}\n"
        "A friendly math + chat bot written in Python with the standard library only.\n"
        f"Source: {GITHUB_URL}\n"
        "No accounts, no tracking — just safe AST-based arithmetic."
    )


def _build_commands() -> dict[str, Command]:
    entries = [
        Command("start", "Show the welcome message", _cmd_start, "chat"),
        Command("help", "How to talk to the bot", _cmd_help, "chat"),
        Command("commands", "Show every command with examples", _cmd_commands, "chat"),
        Command("joke", "Hear a (mostly) math joke", _cmd_joke, "chat"),
        Command("quote", "Get a quote about mathematics", _cmd_quote, "chat"),
        Command("time", "Current UTC and IST time", _cmd_time, "chat"),
        Command("date", "Today's date in UTC and IST", _cmd_date, "chat"),
        Command("calc", "Evaluate any expression, e.g. /calc 2*(3+4)", _cmd_calc, "math"),
        Command("prime", "Check whether a number is prime", _cmd_prime, "math"),
        Command("factor", "Prime factorization of a number", _cmd_factor, "math"),
        Command("quad", "Solve ax²+bx+c=0, e.g. /quad 1 -3 2", _cmd_quad, "math"),
        Command("percent", "Percentage of a value, e.g. /percent 15 of 200", _cmd_percent, "math"),
        Command("stats", "Mean, median, min, max, stdev of numbers", _cmd_stats, "math"),
        Command("interest", "Simple & compound interest over years", _cmd_interest, "math"),
        Command("bmi", "Body mass index from kg and cm", _cmd_bmi, "tools"),
        Command("convert", "Convert units, e.g. /convert 5 km to mi", _cmd_convert, "tools"),
        Command("base", "Convert number bases, e.g. /base 255 10 16", _cmd_base, "tools"),
        Command("dice", "Roll dice, e.g. /dice 2 6", _cmd_dice, "tools"),
        Command("coin", "Flip a coin", _cmd_coin, "tools"),
        Command("random", "Random integer in a range", _cmd_random, "tools"),
        Command("echo", "Repeat your text back", _cmd_echo, "general"),
        Command("id", "Show chat and user ids", _cmd_id, "general"),
        Command("changelog", "What's new in the bot", _cmd_changelog, "general"),
        Command("github", "Link to the source code on GitHub", _cmd_github, "general"),
        Command("about", "About this bot and its version", _cmd_about, "general"),
    ]
    return {entry.name: entry for entry in entries}


COMMANDS: dict[str, Command] = _build_commands()


def parse_command(text: str) -> tuple[str, str, str] | None:
    """Split ``/name@bot args`` into ``(name, target, argument)``."""
    stripped = (text or "").strip()
    if not stripped.startswith("/"):
        return None
    head, _, rest = stripped.partition(" ")
    name, _, target = head[1:].partition("@")
    if not name:
        return None
    return name.lower(), target.lower(), rest.strip()


def handle_command(
    text: str,
    *,
    chat_id: int | str | None = None,
    chat_type: str = "private",
    user_name: str = "",
    bot_username: str | None = None,
    rng: random.Random | None = None,
    now: datetime | None = None,
) -> str | None:
    """Run the matching command, or return ``None`` if the name is unknown/not ours."""
    parsed = parse_command(text)
    if parsed is None:
        return None
    name, target, argument = parsed
    if target and bot_username and target != bot_username.lower():
        return None
    command = COMMANDS.get(name)
    if command is None:
        return None
    ctx = CommandContext(
        text=text,
        argument=argument,
        args=argument.split(),
        chat_id=chat_id,
        chat_type=chat_type,
        user_name=user_name,
        rng=rng,
        now=now,
    )
    return command.handler(ctx)


def command_menu() -> list[dict[str, str]]:
    """Payload for Telegram's ``setMyCommands`` (name + description pairs)."""
    return [
        {"command": command.name, "description": command.description[:256]}
        for command in COMMANDS.values()
    ]
