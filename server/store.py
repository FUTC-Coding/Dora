"""Scrolling history for the dashboard: seconds per minute and app, opens and sessions, in SQLite.
Only when and how long, never what. Lives in /var/lib/dora on the server."""

import collections
import datetime as dt
import json
import sqlite3
import threading

from anger import DAY_STARTS, IG, TT


class Store:
    def __init__(self, path, tz):
        self.tz = tz
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS scroll(minute INTEGER, app TEXT, s REAL, PRIMARY KEY(minute, app));
            CREATE TABLE IF NOT EXISTS opens(t REAL, app TEXT);
            CREATE TABLE IF NOT EXISTS moods(t REAL, mood INTEGER);
            CREATE TABLE IF NOT EXISTS sessions(start REAL, end REAL, data TEXT);
        """)
        self.pending = collections.Counter()

    def add(self, t, counted, events):
        with self.lock:
            if counted:
                self.pending[int(t // 60), counted[0]] += counted[1]
            for e in events:
                if e[0] == "open":
                    self.db.execute("INSERT INTO opens VALUES(?,?)", e[1:])
                elif e[0] == "mood":
                    self.db.execute("INSERT INTO moods VALUES(?,?)", e[1:])
                elif e[0] == "session":
                    self.db.execute("INSERT INTO sessions VALUES(?,?,?)", (e[1]["start"], e[1]["end"], json.dumps(e[1])))
            if events:
                self._flush()

    def _flush(self):
        for (minute, app), s in self.pending.items():
            self.db.execute("INSERT INTO scroll VALUES(?,?,?) ON CONFLICT(minute, app) DO UPDATE SET s = s + excluded.s", (minute, app, s))
        self.pending.clear()
        self.db.commit()

    def flush(self):
        with self.lock:
            self._flush()

    def day(self, t):
        d = dt.datetime.fromtimestamp(t, self.tz)
        return d.date() - dt.timedelta(days=d.hour < DAY_STARTS)

    def stats(self, now, days=14):
        today = self.day(now)
        dates = [today - dt.timedelta(days=i) for i in range(days - 1, -1, -1)]
        start = dt.datetime.combine(dates[0], dt.time(DAY_STARTS), self.tz).timestamp()
        with self.lock:
            self._flush()
            scroll = self.db.execute("SELECT minute, app, s FROM scroll WHERE minute >= ?", (int(start // 60),)).fetchall()
            opens = self.db.execute("SELECT t FROM opens WHERE t >= ?", (start,)).fetchall()
            furious = self.db.execute("SELECT t FROM moods WHERE mood = 3 AND t >= ?", (start,)).fetchall()
            sessions = self.db.execute("SELECT data FROM sessions WHERE start >= ? ORDER BY start", (start,)).fetchall()
            first = self.db.execute("SELECT min(t) FROM opens").fetchone()[0]
        per = {d: {"date": d.isoformat(), IG: 0.0, TT: 0.0, "opens": 0, "furious": 0, "longest": 0.0} for d in dates}
        hours = [0.0] * 24
        for minute, app, s in scroll:
            d = self.day(minute * 60)
            if d in per and app in (IG, TT):
                per[d][app] += s / 60
                hours[dt.datetime.fromtimestamp(minute * 60, self.tz).hour] += s / 60
        for rows, key in ((opens, "opens"), (furious, "furious")):
            for (t,) in rows:
                if self.day(t) in per:
                    per[self.day(t)][key] += 1
        sessions = [json.loads(x) for (x,) in sessions]
        for s in sessions:
            d = per.get(self.day(s["start"]))
            if d:
                d["longest"] = max(d["longest"], (s[IG] + s[TT]) / 60)
        # averages count only days since the first scroll ever seen (and not before the window)
        seen = 0 if first is None else min(days, (today - self.day(first)).days + 1)
        return dict(days=[{k: round(v, 2) if isinstance(v, float) else v for k, v in d.items()} for d in per.values()],
                    hours=[round(h / seen, 2) if seen else 0 for h in hours], days_seen=seen,
                    sessions=sessions[-40:][::-1])
