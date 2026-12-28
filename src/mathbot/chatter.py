"""Friendly small-talk replies for private chats.

Rule-based and offline on purpose: no API keys, no network, fully testable.
"""
from __future__ import annotations

import random
import re

from .extras import flip_coin

JOKES = (
    "Why was the equal sign so humble? Because it knew it wasn't greater or less than anyone else.",
    "Why do plants hate math? It gives them square roots.",
    "Parallel lines have so much in common... it's a shame they'll never meet.",
    "There are 10 types of people: those who understand binary and those who don't.",
    "Why did the number 7 break up with 9? Because 9 was too needy.",
    "A programmer's wife tells him: 'Run to the store and get a loaf of bread. If they have eggs, get a dozen.' He comes home with 12 loaves of bread.",
)

QUOTES = (
    "Math is not about numbers, equations, or algorithms: it is about understanding. — William Thurston",
    "Pure mathematics is, in its way, the poetry of logical ideas. — Albert Einstein",
    "Mathematics knows no races or geographic boundaries. — David Hilbert",
    "The only way to learn mathematics is to do mathematics. — Paul Halmos",
    "If I have ever made any valuable discoveries, it has been due more to patient attention. — Isaac Newton",
)

_RULES: tuple[tuple[re.Pattern[str], tuple[str, ...]], ...] = (
    (re.compile(r"\b(good\s+(morning|afternoon|evening)|hi|hello|hey+|yo|hiya|namaste|hola)\b", re.I),
     ("Hey {name}! 👋 What can I calculate for you today?",
      "Hello {name}! Send me a sum like `5*8` or type /commands to see everything I can do.",
      "Hi {name}! Ready when you are — maths, conversions, or a bad joke.")),
    (re.compile(r"\bgood\s*night\b", re.I), ("Good night {name}! Rest well 🌙",)),
    (re.compile(r"\bhow\s+(are|r)\s+(you|u)\b|\bhow'?s\s+it\s+going\b|\bwhat'?s\s+up\b", re.I),
     ("Running at full battery, {name}! All circuits green — what can I solve?",
      "Excellent — zero division errors so far today. How about you, {name}?")),
    (re.compile(r"\b(who\s+are\s+you|what\s+are\s+you|your\s+name|what'?s\s+your\s+name|introduce\s+yourself)\b", re.I),
     ("I'm the Telegram Math Bot — a friendly calculator that chats a little too. Try /help or /commands.",)),
    (re.compile(r"\b(who\s+made\s+you|who\s+created\s+you|your\s+creator|who\s+built\s+you)\b", re.I),
     ("I'm open-source and built in Python with only the standard library. Source: /github",)),
    (re.compile(r"\b(thank\s+you|thanks|thx|ty)\b", re.I),
     ("Anytime, {name}! 😊", "You're welcome, {name}!", "Happy to help — send another sum whenever.")),
    (re.compile(r"\b(bye\s+bye|goodbye|bye|see\s+you|see\s+ya|cya|later)\b", re.I),
     ("See you later, {name}! 👋", "Bye {name} — ping me whenever you need a number crunched.")),
    (re.compile(r"\b(what\s+time|what'?s\s+the\s+time|current\s+time)\b", re.I),
     ("Use /time to get the current UTC and IST time!",)),
    (re.compile(r"\b(what\s+(day|date)|today'?s\s+date|what'?s\s+the\s+date)\b", re.I),
     ("Use /date to get today's date.",)),
    (re.compile(r"\b(tell\s+me\s+a\s+joke|joke|make\s+me\s+laugh)\b", re.I),
     ("Try /joke for one of my finest (mostly) math jokes.",)),
    (re.compile(r"\b(can\s+you\s+help|help\s+me|i\s+need\s+help)\b", re.I),
     ("Of course! Send arithmetic like `12*8`, or type /commands for the full toolbox.",)),
    (re.compile(r"\b(how\s+old\s+are\s+you|your\s+age)\b", re.I),
     ("I'm versioned, not aged — see /changelog for my releases.",)),
    (re.compile(r"\b(love\s+you|marry\s+me|be\s+my\s+(friend|girlfriend|boyfriend))\b", re.I),
     ("That's sweet, {name}, but I'm a bot — I only have eyes for equations 😄",)),
    (re.compile(r"\b(how\s+do\s+you\s+work|what\s+can\s+you\s+do)\b", re.I),
     ("I read messages, spot arithmetic, and evaluate it safely with an AST whitelist. /commands has the full list.",)),
    (re.compile(r"\b(yes|yeah|yep|ok|okay|sure|nice|cool|awesome|great|wow)\b", re.I),
     ("👍", "Cool! What next?", "Nice — give me another one.")),
    (re.compile(r"\b(no|nope|nah)\b", re.I), ("Fair enough — I'll be here if you need a calculation.",)),
    (re.compile(r"\b(flip\s+a\s+coin|coin\s+flip)\b", re.I), ("🪙 {coin}",)),
)


def chat_reply(text: str, *, user_name: str = "", rng: random.Random | None = None) -> str | None:
    """Return a friendly reply for small talk, or ``None`` if nothing matches."""
    cleaned = (text or "").strip()
    if not cleaned:
        return None
    name = user_name.strip() or "friend"
    chooser = rng or random.Random()
    for pattern, replies in _RULES:
        if pattern.search(cleaned):
            template = chooser.choice(replies)
            if "{coin}" in template:
                template = template.replace("{coin}", flip_coin(chooser))
            return template.format(name=name)
    return None
