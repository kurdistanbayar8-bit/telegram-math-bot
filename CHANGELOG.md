# Changelog

All notable changes to this project are documented here.

## [2.0.0] — 2026-12-28

### Added
- **25 slash commands** with a grouped menu (`/commands`) and Telegram's native
  command menu via `setMyCommands` (`mathbot --setup`).
- **Friendly chatter** in private chats (greetings, thanks, goodbyes, "who are
  you", time/date nudges, coin flip) and via `@bot` mentions in groups.
- **Math tools**: `/prime`, `/factor`, `/quad` (real & complex roots),
  `/percent`, `/stats`, `/interest`.
- **Unit & base tools**: `/convert` (length, mass, temperature, time, data,
  speed), `/base` (bases 2–36), `/bmi`.
- **Fun tools**: `/dice`, `/coin`, `/random`, `/joke`, `/quote`, `/time`, `/date`.
- **Info commands**: `/changelog`, `/github`, `/about`, `/id`, `/echo`.
- Tests: 164 pytest tests covering commands, chatter, extras, routing, and the
  HTTP mock Bot API.

### Changed
- `build_reply()` now routes **commands → arithmetic → chatter**, and accepts
  `user_name` and `bot_username` for personalised replies and group mentions.
- `MathBot` passes sender name and bot username to the reply builder.
- `WELCOME_TEXT` and `HELP_TEXT` mention `/commands`.

## [1.0.0] — 2026-12-28

### Added
- Safe AST-based arithmetic evaluator (never `eval`), supports `+ - * / // % ^`,
  parentheses, `× ÷ −` normalisation, thousands separators, `sqrt`, `abs`,
  `round`, `floor`, `ceil`, `sin`, `cos`, `tan`, `log`, `log10`, `factorial`,
  `pi`, `e`, `tau`.
- Long-polling bot with offset tracking, `/start`, `/help`, group rules.
- Stdlib Telegram Bot API client; CLI (`--check`, `--once`, `--api-base`).
- Offline mock-API integration tests and `scripts/demo_offline.py`.
- Standalone single-file poller `scripts/poll_once.py` for cron / scheduled runs.
