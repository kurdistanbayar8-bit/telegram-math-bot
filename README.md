# Telegram Math Bot 🤖

A friendly Telegram bot that **does your maths and chats with you** — built with
the Python standard library only (no third-party packages, no API keys except the
bot token).

- Send `1+1` → it replies `1+1 = 2`
- Send `hello` → it chats back
- Type `/` → Telegram shows the full **command menu** (25 commands)
- Safe expression engine: parsed with `ast`, never `eval`

**Source:** https://github.com/kurdistanbayar8-bit/telegram-math-bot
**Live bot:** [@Idiidid_ididii_bot](https://t.me/Idiidid_ididii_bot)

---

## ✨ Features

| Area | What you get |
|---|---|
| **Math scanning** | Any message containing arithmetic is solved: `What is 2*(3+4)?`, `calc 144/12`, `6 × 7`, `sqrt(16)+2^3`, `1,000+2` |
| **Chatter** | Greetings, thanks, goodbyes, "who are you", time/date nudge, coin flip — in private chats and when @mentioned in groups |
| **Slash commands** | 25 commands: math, conversions, stats, finance, fun, and bot info — listed in Telegram's command menu |
| **Groups** | Quiet unless there's maths, a command, or the bot is @mentioned — never spams |
| **Safety** | AST whitelist evaluator, 200-char limit, exponent/size caps, helpful error replies instead of crashes |
| **Zero deps** | Pure standard library (`urllib`, `ast`, `re`, `random`, `datetime`, `math`) — Python 3.11+ |

---

## 🧮 Slash commands

### 💬 Chat
| Command | Description |
|---|---|
| `/start` | Welcome message |
| `/help` | How to use the bot, with examples |
| `/commands` | Every command grouped with descriptions |
| `/joke` | A (mostly) math joke |
| `/quote` | A quote about mathematics |
| `/time` | Current UTC and IST time |
| `/date` | Today's date in UTC and IST |

### ➗ Math
| Command | Example | Result |
|---|---|---|
| `/calc` | `/calc 2*(3+4)` | `2*(3+4) = 14` |
| `/prime` | `/prime 97` | `97 is prime ✅` |
| `/factor` | `/factor 360` | `360 = 2^3 × 3^2 × 5` |
| `/quad` | `/quad 1 -3 2` | Discriminant + roots (real, repeated, or complex) |
| `/percent` | `/percent 15 of 200` | `15% of 200 = 30` |
| `/stats` | `/stats 2 4 4 4 5 5 7 9` | count, sum, mean, median, min, max, range, stdev |
| `/interest` | `/interest 1000 10 2` | simple & compound interest |

### 🛠 Tools
| Command | Example | Result |
|---|---|---|
| `/convert` | `/convert 5 km to mi` | `5 km = 3.106856 mi` (length, mass, temperature, time, data, speed) |
| `/base` | `/base 255 10 16` | `255 (base 10) = ff (base 16)` (bases 2–36) |
| `/bmi` | `/bmi 70 175` | `BMI: 22.9 (normal)` |
| `/dice` | `/dice 2 6` | 🎲 3, 5 (total 8) |
| `/coin` | `/coin` | 🪙 Heads / Tails |
| `/random` | `/random 1 100` | 🎲 42 |

### ⚙️ General
`/echo <text>` · `/id` · `/changelog` · `/github` · `/about`

---

## 🚀 Quick start

```bash
git clone https://github.com/kurdistanbayar8-bit/telegram-math-bot.git
cd telegram-math-bot

export TELEGRAM_BOT_TOKEN="123456:your-token-from-@BotFather"

# 1. Verify the token
PYTHONPATH=src python3 -m mathbot --check
# -> Connected as @your_bot (id=...)

# 2. Register the command menu shown when users type "/"
PYTHONPATH=src python3 -m mathbot --setup
# -> Registered 25 commands as the bot menu.

# 3. Run the bot (long polling)
PYTHONPATH=src python3 -m mathbot
```

Or install the package and use the `mathbot` entry point:

```bash
python3 -m pip install -e .
mathbot --check && mathbot --setup && mathbot
```

Process one batch and exit (cron / smoke tests):

```bash
PYTHONPATH=src python3 -m mathbot --once
```

> The bot token is read **only** from the `TELEGRAM_BOT_TOKEN` environment
> variable — it is never written to project files or logs.

---

## 🧪 Tests & offline demo

```bash
cd telegram-math-bot
python3 -m pytest            # 164 tests: calculator, commands, chatter, extras, HTTP mock, CLI

# No token needed — runs the bot against a local fake Bot API:
PYTHONPATH=src python3 scripts/demo_offline.py
```

The suite covers the AST calculator and its safety limits, every command's
happy path and error path, chatter rules, unit conversions, and an end-to-end
run of the bot and CLI against a mock Telegram Bot API server.

---

## 🗂 Project layout

```
telegram-math-bot/
├── src/mathbot/
│   ├── calculator.py       # Safe AST evaluator + number formatting
│   ├── extras.py           # Prime, factor, quadratic, units, stats, bmi, interest, dice
│   ├── query.py            # Extracts the math question from chat text
│   ├── commands.py         # 25-command registry, dispatcher, setMyCommands payload
│   ├── chatter.py          # Rule-based small talk (offline, testable)
│   ├── bot.py              # Update loop, routing (commands → math → chatter)
│   ├── telegram_client.py  # Stdlib Bot API client (getMe/getUpdates/sendMessage/setMyCommands)
│   └── __main__.py         # CLI (--check, --setup, --once, --api-base, --poll-timeout)
├── scripts/
│   ├── demo_offline.py     # Fake Bot API demo (no token needed)
│   └── poll_once.py        # Standalone single-file poller for cron / scheduled runs
├── tests/                  # 164 pytest tests
├── .github/workflows/ci.yml
├── CHANGELOG.md
├── LICENSE
└── pyproject.toml
```

### How it works

```
Telegram Bot API  <-->  TelegramClient (getUpdates / sendMessage / setMyCommands)
                            │
                        MathBot (long-poll loop)
                            │
                build_reply(text, chat_type, user_name, bot_username)
                            │
      slash command? ──► commands.handle_command
      arithmetic?    ──► query.solve_question ──► calculator.evaluate (AST whitelist)
      small talk?    ──► chatter.chat_reply (private chat or @mention)
```

---

## 📝 Changelog

See [CHANGELOG.md](CHANGELOG.md).

## 📄 License

[MIT](LICENSE)
