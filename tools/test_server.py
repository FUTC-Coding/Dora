"""A stand-in for DORA's server, to try her on your desk before you set up the real one.

In firmware/main/secrets.h set ANGER_URL to "http://<this computer's IP>:8787/mood", leave ANGER_CERT out
and flash. Then run this script and type:
  0 to 3, or happy / annoyed / angry / furious    to change DORA's mood
  a clip id from voice/lines.tsv, e.g. yell1       to make her say that line

Usage:  python tools/test_server.py
Your computer may ask to let Python through the firewall: allow it on private networks. Plain http, so only
use it at home.
"""

import csv
import hmac
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / "firmware" / "main" / "secrets.h"
PORT = 8787
NAMES = ["happy", "annoyed", "angry", "furious"]

state = {"mood": 0, "say": "", "say_n": time.time_ns() // 1000}
lock = threading.Lock()
seen = set()


def token():
    if not SECRETS.exists():
        raise SystemExit("copy firmware/main/secrets.example.h to secrets.h and fill it in first")
    m = re.search(r'^#define\s+ANGER_TOKEN\s+"([^"]+)"', SECRETS.read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit(f"no ANGER_TOKEN in {SECRETS}")
    return m.group(1)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60
    want = b""

    def do_GET(self):
        got = self.headers.get("Authorization", "").encode("latin-1", "replace")
        if not hmac.compare_digest(got, self.want):
            code, body = 401, {"error": "unauthorized"}
        elif self.path != "/mood":
            code, body = 404, {"error": "not found"}
        else:
            with lock:
                code, body = 200, dict(state)
                new = self.client_address[0] not in seen
                seen.add(self.client_address[0])
            if new:
                print(f"DORA is here ({self.client_address[0]})")
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def main():
    Handler.want = f"Bearer {token()}".encode()
    with (ROOT / "voice" / "lines.tsv").open(encoding="utf-8") as f:
        ids = {r["id"] for r in csv.DictReader(f, delimiter="\t")}
    server = ThreadingHTTPServer(("", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"waiting for DORA on port {PORT}. Type a mood (0-3) or a clip id, Ctrl+C to stop.")
    while True:
        try:
            text = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return
        with lock:
            if text in NAMES or text in ("0", "1", "2", "3"):
                state["mood"] = NAMES.index(text) if text in NAMES else int(text)
            elif text in ids:
                state["say"] = text
                state["say_n"] += 1
            elif text:
                print("not a mood or a clip id")


if __name__ == "__main__":
    main()
