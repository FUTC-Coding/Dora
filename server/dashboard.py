"""DORA's dashboard: stats and settings, on 127.0.0.1:8788. Tailscale serves it inside the tailnet only
(tailscale serve, see install.sh); nginx doesn't know about it. No login: being on the tailnet is the login.

Because the browser of someone on the tailnet could be tricked by some website into sending requests here,
only the tailnet's names for this machine are accepted as Host (DNS rebinding), and changes need a header
that other websites can't set (cross-site requests)."""

import ipaddress
import json
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8788
WWW = Path(__file__).resolve().parent / "dashboard"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "text/javascript; charset=utf-8", ".woff2": "font/woff2", ".svg": "image/svg+xml"}
TAILNET = [ipaddress.ip_network("100.64.0.0/10"), ipaddress.ip_network("fd7a:115c:a1e0::/48")]
NAME = os.environ.get("DORA_HOST", "").strip(".").lower()   # this machine's full name in the tailnet, e.g. dora.example.ts.net
LOCAL = {"localhost", "127.0.0.1"}


def host_ok(header):
    host = re.sub(r":\d+$", "", header or "").strip("[]").lower()
    if host in LOCAL or (NAME and host in (NAME, NAME.split(".")[0])):
        return True
    try:
        return any(ipaddress.ip_address(host) in n for n in TAILNET)
    except ValueError:
        return False


def make_handler(api):
    files = {("/" + f.relative_to(WWW).as_posix()): f for f in WWW.rglob("*") if f.is_file() and f.suffix in TYPES}
    files["/"] = WWW / "index.html"

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 60

        def do_GET(self):
            if not host_ok(self.headers.get("Host")):
                return self.reply(403, {"error": "wrong host"})
            path = self.path.split("?")[0]
            if path == "/api/live":
                return self.reply(200, api["live"]())
            if path == "/api/stats":
                return self.reply(200, api["stats"]())
            if path == "/api/trace":
                return self.reply(200, api["trace"]())
            if path in files:
                f = files[path]
                return self.send(200, TYPES[f.suffix], f.read_bytes(),
                                 "max-age=604800" if f.suffix == ".woff2" else "no-cache")
            self.reply(404, {"error": "not found"})

        def do_POST(self):
            if not host_ok(self.headers.get("Host")) or self.headers.get("X-Dora") != "1":
                self.close_connection = True
                return self.reply(403, {"error": "refused"})
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 <= size <= 2048:
                    raise ValueError("too long")
                body = json.loads(self.rfile.read(size) or b"{}")
                if not isinstance(body, dict):
                    raise ValueError("not an object")
                if self.path == "/api/settings":
                    return self.reply(200, api["settings"](body))
            except ValueError as e:
                self.close_connection = True
                return self.reply(400, {"error": str(e)})
            if self.path.startswith("/api/") and api["command"](self.path[4:], body):
                return self.reply(200, {"ok": True})
            self.reply(400, {"error": "bad request"})

        def reply(self, code, obj):
            self.send(code, "application/json", json.dumps(obj).encode(), "no-store")

        def send(self, code, ctype, body, cache):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; "
                             "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Handler


def start(api):
    server = ThreadingHTTPServer(("127.0.0.1", PORT), make_handler(api))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"dashboard on 127.0.0.1:{PORT}", flush=True)
