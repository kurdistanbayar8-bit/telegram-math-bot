import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from mathbot.bot import MathBot
from mathbot.telegram_client import TelegramApiError, TelegramClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TOKEN = "TEST-TOKEN"


def make_update(update_id: int, text: str, *, chat_id: int = 123) -> dict[str, Any]:
    return {
        "update_id": update_id,
        "message": {
            "message_id": update_id * 10,
            "from": {"id": 99, "is_bot": False, "first_name": "Tester"},
            "chat": {"id": chat_id, "type": "private"},
            "date": 0,
            "text": text,
        },
    }


class MockTelegram:
    def __init__(self, updates: list[dict[str, Any]]):
        self.pending = updates
        self.sent: list[dict[str, Any]] = []
        self.paths: list[str] = []
        self.http_errors: list[tuple[str, int, str]] = []

    def handler(self):
        state = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                state.paths.append(self.path)
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length) or b"{}")
                method = self.path.rsplit("/", 1)[-1]
                if not self.path.startswith(f"/bot{TOKEN}/"):
                    self._send({"ok": False, "error_code": 401, "description": "Unauthorized"})
                elif method == "getMe":
                    self._send({"ok": True, "result": {"id": 1, "username": "mock_bot"}})
                elif method == "getUpdates":
                    updates = [] if body.get("offset") is not None else state.pending
                    state.pending = []
                    self._send({"ok": True, "result": updates})
                elif method == "sendMessage":
                    state.sent.append(body)
                    self._send({"ok": True, "result": {"message_id": len(state.sent)}})
                else:
                    self._send({"ok": False, "error_code": 404, "description": "Not Found"})

            def _send(self, payload: dict[str, Any]) -> None:
                data = json.dumps(payload).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args: Any) -> None:
                pass

        return Handler


def run_mock_server(mock: MockTelegram):
    server = ThreadingHTTPServer(("127.0.0.1", 0), mock.handler())
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def test_bot_replies_through_http_bot_api() -> None:
    mock = MockTelegram([make_update(7, "1+1")])
    server = run_mock_server(mock)
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        client = TelegramClient(TOKEN, api_base=base, timeout=5)
        bot = MathBot(client)
        handled = bot.poll_once(timeout=0)
    finally:
        server.shutdown()
        server.server_close()

    assert handled == 1
    assert mock.sent == [{"chat_id": 123, "text": "1+1 = 2", "reply_to_message_id": 70}]
    assert mock.paths == [f"/bot{TOKEN}/getUpdates", f"/bot{TOKEN}/sendMessage"]


def test_client_surfaces_api_errors() -> None:
    mock = MockTelegram([])
    server = run_mock_server(mock)
    try:
        base = f"http://127.0.0.1:{server.server_port}/botWRONG-TOKEN"
        client = TelegramClient("WRONG-TOKEN", api_base=base, timeout=5)
        try:
            client.get_me()
        except TelegramApiError as exc:
            assert exc.code == 401
            assert "Unauthorized" in exc.description
        else:  # pragma: no cover - the call must fail
            raise AssertionError("expected TelegramApiError")
    finally:
        server.shutdown()
        server.server_close()


def test_cli_once_mode_end_to_end() -> None:
    mock = MockTelegram([make_update(11, "What is 6*7?")])
    server = run_mock_server(mock)
    env = dict(os.environ, TELEGRAM_BOT_TOKEN=TOKEN, PYTHONPATH=str(PROJECT_ROOT / "src"))
    try:
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "mathbot",
                "--once",
                "--api-base",
                f"http://127.0.0.1:{server.server_port}",
            ],
            cwd=PROJECT_ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
    finally:
        server.shutdown()
        server.server_close()

    assert completed.returncode == 0, completed.stderr
    assert "Handled 1 update(s)." in completed.stdout
    assert mock.sent == [{"chat_id": 123, "text": "6*7 = 42", "reply_to_message_id": 110}]
