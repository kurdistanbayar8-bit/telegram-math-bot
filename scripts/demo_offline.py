"""Offline demo: run the bot against a local fake Telegram Bot API.

No token or internet connection needed. Shows exactly what the bot would reply.

Usage:
    PYTHONPATH=src python3 scripts/demo_offline.py
"""
from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mathbot import MathBot, TelegramClient  # noqa: E402

QUESTIONS = ["1+1", "What is 2 * (3 + 4)?", "6 × 7", "sqrt(16) + 2^3", "/start"]


def _update(update_id: int, text: str) -> dict:
    return {
        "update_id": update_id,
        "message": {
            "message_id": update_id * 10,
            "from": {"id": 42, "is_bot": False, "first_name": "Demo"},
            "chat": {"id": 42, "type": "private"},
            "date": 0,
            "text": text,
        },
    }


class FakeTelegram:
    def __init__(self, updates: list[dict]):
        self.updates = updates
        self.replies: list[dict] = []
        self._served = False

    def handler(self):
        state = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length) or b"{}")
                method = self.path.rsplit("/", 1)[-1]
                if method == "getUpdates":
                    result = [] if state._served else state.updates
                    state._served = True
                    self._send({"ok": True, "result": result})
                elif method == "sendMessage":
                    state.replies.append(body)
                    self._send({"ok": True, "result": {"message_id": len(state.replies)}})
                else:
                    self._send({"ok": False, "error_code": 404, "description": "Not Found"})

            def _send(self, payload: dict) -> None:
                data = json.dumps(payload).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args) -> None:
                pass

        return Handler


def main() -> int:
    fake = FakeTelegram([_update(1 + index, text) for index, text in enumerate(QUESTIONS)])
    server = ThreadingHTTPServer(("127.0.0.1", 0), fake.handler())
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        client = TelegramClient("DEMO-TOKEN", api_base=f"http://127.0.0.1:{server.server_port}")
        handled = MathBot(client).poll_once(timeout=0)
    finally:
        server.shutdown()
        server.server_close()

    print(f"Handled {handled} update(s):")
    for question, reply in zip(QUESTIONS, fake.replies):
        print(f"\nYou: {question}")
        print(f"Bot: {reply['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
