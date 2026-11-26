"""DORA's server. Runs on 127.0.0.1:8787 behind nginx (HTTPS); install.sh sets it up.

It answers DORA and nobody else: GET /mood with "Authorization: Bearer <token>" (/etc/dora/token, the
ANGER_TOKEN in the firmware's secrets.h) -> {"mood": 0..3, "say": "<clip id>", "say_n": K}

The dashboard (dashboard.py) is a second, separate server on 127.0.0.1:8788 that only Tailscale serves.

The anger engine (anger.py) runs here once a second on the byte counters that dora-counters.service
writes to /run/dora-counters. Standard library only.
"""

import datetime
import hmac
import json
import os
import re
import signal
import sys
import threading
import time
import traceback
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo

import dashboard
from anger import SETTINGS, Anger, check_settings
from store import Store

PORT = 8787
TZ = ZoneInfo(os.environ.get("DORA_TZ") or "UTC")   # for "morning", "late night" and where a day starts
COUNTERS = Path("/run/dora-counters/counters.json")
STATE = Path(os.environ.get("STATE_DIRECTORY", "/tmp"))
SAVED, SETTINGS_FILE = STATE / "anger.json", STATE / "settings.json"
MANUAL_S = 30 * 60                  # a pinned mood or a speed-up ends by itself
APPS = ("instagram", "tiktok")
TOKEN = (Path(os.environ["CREDENTIALS_DIRECTORY"]) / "token").read_text().strip()   # from systemd
if len(TOKEN) < 24:
    raise SystemExit("token is missing or too short")

# say_n starts at the clock, so after a restart it can't match a number DORA has already seen;
# the empty clip keeps DORA quiet when she notices the new number
state = {"mood": 0, "say": "", "say_n": time.time_ns() // 1000}
last_poll = {"t": 0.0}
manual = {"until": 0.0, "speed_until": 0.0}
seen = {"feed": 0.0, "traffic": 0.0}   # last counter file, last byte of anything through the exit node
engine = Anger()
trace = deque(maxlen=7200)   # (t, instagram up, down, tiktok up, down, session app)
lock = threading.RLock()
stop = threading.Event()


def say(clip):   # with the lock held
    state["say"] = clip
    state["say_n"] += 1


def read_counters():
    """{name: bytes, "t": when}, or None if the feed is missing or old"""
    try:
        d = json.loads(COUNTERS.read_text())
        return d if time.time() - d["t"] < 4 else None
    except (OSError, ValueError, KeyError):
        return None


def tick(prev, cur):
    now = time.time()
    # a counter that went backwards was reset: skip that second
    down = {a: max(0, cur[a + "_down"] - prev[a + "_down"]) for a in APPS} if cur and prev else {}
    with lock:
        if cur:
            seen["feed"] = now
            if prev and cur["all_up"] > prev["all_up"]:
                seen["traffic"] = now
        if now >= manual["speed_until"]:
            engine.speed = 1
        was = engine.app, engine.mood
        if cur and prev:
            trace.append((int(cur["t"]), *(cur[k] - prev[k] for a in APPS for k in (a + "_up", a + "_down")), engine.app))
        t = cur["t"] if cur else now
        clip = engine.step(t, down, datetime.datetime.now(TZ))
        events, engine.events = engine.events, []
        store.add(t, engine.counted, events)
        if now >= manual["until"]:
            state["mood"] = engine.mood
            if clip:
                say(clip)
        if clip or (engine.app, engine.mood) != was:
            print(f"app {engine.app}, mood {engine.mood}, meter {engine.meter:.1f}, opens {engine.opens}"
                  + (f", says {clip}" if clip else ""), flush=True)
        return engine.save()


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)


# ---- for the dashboard
def get_state():
    now = time.time()
    with lock:
        return dict(mood=state["mood"], online=now - last_poll["t"] < 3,
                    auto=now >= manual["until"], speed=engine.speed, feed=now - seen["feed"] < 5,
                    phone_s=round(now - seen["traffic"]) if seen["traffic"] else None,
                    app=engine.app, meter=round(engine.meter, 2), opens=engine.opens,
                    today_min=round(engine.today_s / 60, 1))


def command(path, body):
    """True if it was a valid command:
    /say       {"id": "yell1"}  DORA plays that clip
    /set_mood  {"mood": 2}      pins that mood (and the engine stays quiet) for 30 min, or until ...
    /auto      {}               ... the anger engine is back in charge
    /speed     {"speed": 10}    she gets angry faster, for trying it out; back to 1 after 30 min
    """
    clip, mood, speed = body.get("id"), body.get("mood"), body.get("speed")
    now = time.time()
    with lock:
        if path == "/say" and isinstance(clip, str) and re.fullmatch(r"[a-z0-9_]{1,31}", clip):
            say(clip)
            engine.quiet_until = max(engine.quiet_until, now + 10)   # don't talk over it
        elif path == "/set_mood" and type(mood) is int and 0 <= mood <= 3:
            state["mood"] = mood
            manual["until"] = now + MANUAL_S
        elif path == "/auto":
            manual["until"] = 0.0
            state["mood"] = engine.mood
        elif path == "/speed" and type(speed) is int and 1 <= speed <= 30:
            engine.speed = speed
            manual["speed_until"] = now + MANUAL_S
        else:
            return False
        return True


def live():
    """What the dashboard shows about right now."""
    with lock:
        out = get_state()
        out.update(settings=engine.s, limits=SETTINGS, trace=[[r[0], r[2], r[4]] for r in list(trace)[-600:]],
                   session_s=round(engine.sess["instagram"] + engine.sess["tiktok"]) if engine.app else 0,
                   last_s=round(time.time() - engine.last_busy) if engine.last_busy else None)
        return out


def get_trace():
    """Bytes per second for the last 2 h (memory only), for tuning anger.py."""
    with lock:
        return list(trace)


def set_settings(d):
    with lock:
        engine.s = check_settings(d)
        write_json(SETTINGS_FILE, engine.s)
        return engine.s


def load():
    try:
        engine.s = check_settings(json.loads(SETTINGS_FILE.read_text()))
    except (OSError, ValueError, AttributeError):
        pass
    try:
        engine.load(json.loads(SAVED.read_text()))   # after the settings: they decide which mood the meter means
    except (OSError, ValueError, TypeError):
        pass
    state["mood"] = engine.mood   # DORA may ask before the first second is through


def engine_loop():
    prev, saved = None, time.time()
    while not stop.wait(0.5):
        try:
            cur = read_counters()
            if cur and prev and cur["t"] == prev["t"]:
                continue
            keep = tick(prev, cur)
            prev = cur   # after a gap in the feed, start counting afresh
            if time.time() - saved > 15:
                saved = time.time()
                write_json(SAVED, keep)
                store.flush()
        except Exception:   # one bad second must not stop DORA
            traceback.print_exc()
            stop.wait(5)


class Handler(BaseHTTPRequestHandler):
    timeout = 60

    def authorized(self):
        want = f"Bearer {TOKEN}".encode()
        return hmac.compare_digest(self.headers.get("Authorization", "").encode("latin-1", "replace"), want)

    def do_GET(self):
        if not self.authorized():
            return self.reply(401, {"error": "unauthorized"})
        if self.path != "/mood":
            return self.reply(404, {"error": "not found"})
        last_poll["t"] = time.time()
        with lock:
            answer = dict(state)
        self.reply(200, answer)

    def reply(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):   # DORA polls twice a second; don't log every request
        pass


def shut_down():
    """Keep what isn't written yet. A running session ends here in the history."""
    stop.set()
    loop.join(10)
    with lock:
        events, engine.events = engine.events, []
        if engine.app:
            events.append(engine.session_event())
        store.add(time.time(), None, events)
        store.flush()
        write_json(SAVED, engine.save())


if __name__ == "__main__":
    store = Store(STATE / "dora.db", TZ)
    load()
    dashboard.start(dict(live=live, stats=lambda: store.stats(time.time()), trace=get_trace, settings=set_settings, command=command))
    loop = threading.Thread(target=engine_loop, daemon=True)
    loop.start()
    print(f"listening on 127.0.0.1:{PORT}", flush=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    finally:
        shut_down()
