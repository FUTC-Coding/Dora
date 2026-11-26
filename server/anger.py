"""The anger engine: turns "bytes per app per second" into DORA's mood and lines.

Pure logic, no I/O: dora_server.py calls step() once a second; test_anger.py replays traffic through it.

How scrolling is recognised (measured on real phones): both apps load in bursts with quiet gaps of up to
~24 s in between, and almost nothing when idle. So a session OPENS on several busy seconds close together
but not in one go (a background refresh isn't enough: one came as 4 busy seconds in a row, 3.2 MB, then
silence), any busy second keeps it alive, and it CLOSES a minute after the last one. Opening it again after
that is a REOPEN. A quiet gap inside a session never is one: the bytes can't tell a Reel that was loaded
ahead from a quick close and return.

Whether you were still scrolling during a quiet gap only shows afterwards, so a gap counts when traffic
resumes (unless it was a REOPEN), and the silence after you stop never does. So she also only gets angrier
or nags in a second with traffic.

Anger is a meter in minutes: it rises while you scroll and sinks while you stay away.
"""

import random
from collections import deque

# ---- what counts as scrolling
BUSY = 20_000          # bytes down in a second: a busy second
OPEN_BUSY = 5          # this many busy seconds ...
OPEN_SPAN = 6          # ... spread over at least this many seconds ...
OPEN_WINDOW = 15       # ... and at most this many = the app was opened
GAP_MAX = 60           # s: a longer quiet gap never counts as scrolling, even if traffic resumes
REOPEN_GAP = 35        # s of quiet inside a session: counts as scrolling only if traffic goes on after it
REOPEN1 = (60, 120)    # the line says "forty seconds"; a session only closes after a minute
REOPEN2 = 5 * 60       # any quick return

# ---- anger
METER_OVER = 2         # minutes the meter may rise above furious
OPEN_COST_MAX = 3      # minutes an open may add at most
DAY_STARTS = 5         # hour: what "today" means
NIGHT = (0, 5)         # hours
MORNING = (5, 10)
LONGSCROLL = 30 * 60   # the line says thirty minutes
OPEN_LINE_EVERY = 5 * 60   # s between lines about opening the app
QUIET = 12             # s of silence after any line, so she doesn't cut herself off

# ---- settings the dashboard can change: key: (default, min, max, step, unit)
SETTINGS = {
    "annoyed":    (1,   0.5, 60,  0.5, "min"),    # minutes of scrolling until each mood
    "angry":      (5,   1,   90,  0.5, "min"),
    "furious":    (10,  1.5, 120, 0.5, "min"),
    "cool":       (2,   0.5, 10,  0.5, "min/min"),  # anger lost per minute away
    "free_opens": (4,   0,   50,  1,   "opens"),  # opens a day before each further one adds anger
    "open_cost":  (0.5, 0,   3,   0.25, "min"),   # ... this much
    "nag1":       (90,  20,  600, 5,   "s"),      # between lines, per mood (varied a little)
    "nag2":       (75,  20,  600, 5,   "s"),
    "nag3":       (45,  20,  600, 5,   "s"),
    "hold":       (60,  30,  180, 5,   "s"),      # without a busy second: closed
}


def check_settings(d):
    """A full, valid settings dict from a partial one; raises ValueError saying what's wrong."""
    out = {k: v[0] for k, v in SETTINGS.items()}
    for k, v in d.items():
        if k not in SETTINGS:
            raise ValueError(f"unknown setting {k}")
        lo, hi = SETTINGS[k][1:3]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            raise ValueError(f"{k} must be between {lo} and {hi}")
        out[k] = v
    if not out["annoyed"] < out["angry"] < out["furious"]:
        raise ValueError("annoyed must come before angry, and angry before furious")
    return out


# ---- lines (ids from voice/lines.tsv)
IG, TT = "instagram", "tiktok"
OPEN_LINES = {IG: ["annoyed1", "open", "happy3"], TT: ["tiktok", "open2"]}
OPEN_AGAIN = {IG: ["open3", "open", "happy3"], TT: ["tiktok", "open2", "open"]}
NAGS = {1: ["annoyed2", "annoyed3", "annoyed4", "annoyed7", "open"],
        2: ["angry5", "angry6", "threat1", "rant3", "rant7", "rant8"],
        3: ["yell1", "yell3", "yell10", "yell11", "yell18", "rant5"]}
NAGS_IG = {1: ["annoyed5", "annoyed6"]}   # only for Instagram
STOPPED = ["stopped1", "stopped3", "stopped4"]
STOPPED_ANGRY = STOPPED + ["stopped2"]   # the hitman: only if she was angry


class Anger:
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.s = check_settings({})
        self.events = []           # ("open", t, app), ("mood", t, mood), ("session", {...}): the server takes them
        self.counted = None        # (app, seconds) if this step counted as scrolling
        self.sess = {}             # the running session's record
        self.speed = 1             # > 1: everything gets angry faster (for trying it out)
        self.t = None
        self.busy = {IG: deque(), TT: deque()}   # (t, bytes) of busy seconds in the last OPEN_WINDOW
        self.app = None            # app of the running session
        self.last_busy = None      # also kept after closing
        self.resumed = None        # (t, gap) when traffic came back after a REOPEN_GAP
        self.counted_to = None     # scrolling is counted up to here
        self.pending = 0.0         # seconds of a gap that may still turn out to be a REOPEN
        self.session_s = 0         # scaled by speed
        self.peak = 0              # highest mood in this session
        self.long_said = False
        self.next_nag = 0
        self.last_open_line = -1e9
        self.quiet_until = 0
        self.bags = {}             # shuffled lines, so none repeats until all were used
        self.last_line = {}
        # kept across restarts
        self.meter = 0.0
        self.mood = 0
        self.day = None
        self.opens = 0
        self.today_s = 0.0
        self.said_today = []
        self.bursts = 0            # busy seconds since traffic resumed
        self.saved_at = None       # she also calms down while the server is off
        self.was = None            # the app of a session that was running when the server stopped

    KEEP = ("meter", "day", "opens", "today_s", "said_today", "last_busy")

    def save(self):
        return dict({k: getattr(self, k) for k in self.KEEP}, t=self.saved_at if self.t is None else self.t,
                    was=self.was if self.t is None else self.app)

    def load(self, d):
        for k in self.KEEP:
            if k in d:
                setattr(self, k, d[k])
        self.saved_at, self.was = d.get("t"), d.get("was")
        self.mood = self.mood_of(self.meter)

    # ---- helpers
    def moods_at(self):
        return self.s["annoyed"], self.s["angry"], self.s["furious"]

    def mood_of(self, meter):
        return sum(meter >= m - 1e-6 for m in self.moods_at())

    def nag_s(self):
        return self.s[f"nag{max(1, self.mood)}"] * self.rng.uniform(0.8, 1.2)

    def pick(self, key, lines):
        bag = [x for x in self.bags.get(key, []) if x in lines]
        if not bag:
            bag = list(lines)
            self.rng.shuffle(bag)
            if len(bag) > 1 and bag[-1] == self.last_line.get(key):
                bag.reverse()
        self.last_line[key] = line = bag.pop()
        self.bags[key] = bag
        return line

    def once_today(self, what):
        if what in self.said_today:
            return False
        self.said_today.append(what)
        return True

    def shift(self, d):
        """The clock was set back: move every remembered time along with it."""
        for q in self.busy.values():
            for i, (t, n) in enumerate(q):
                q[i] = t + d, n
        for k in ("last_busy", "counted_to"):
            if getattr(self, k) is not None:
                setattr(self, k, getattr(self, k) + d)
        if self.resumed:
            self.resumed = self.resumed[0] + d, self.resumed[1]
        if self.app:
            self.sess["start"] += d
        self.next_nag += d
        self.last_open_line += d
        self.quiet_until += d
        self.t += d

    # ---- one second
    def step(self, t, down, local):
        """t: seconds; down: {app: bytes received since the last step}; local: datetime in the user's
        timezone. Returns the id of a clip to say, or None; self.mood is up to date afterwards."""
        if self.t is not None and t < self.t:
            self.shift(t - self.t)
        if self.t is None and self.saved_at is not None:
            self.meter = max(0.0, self.meter - self.s["cool"] * max(0.0, t - self.saved_at) / 60)
        dt = 1.0 if self.t is None else min(max(t - self.t, 0.0), 5.0)
        self.t = t
        today = local.date().toordinal() - (local.hour < DAY_STARTS)
        if today != self.day:
            self.day, self.opens, self.today_s, self.said_today = today, 0, 0.0, []

        busy_now = []
        for app, q in self.busy.items():
            if down.get(app, 0) >= BUSY * max(dt, 1):
                q.append((t, down[app]))
                busy_now.append(app)
            while q and t - q[0][0] > OPEN_WINDOW:
                q.popleft()
        opening = [a for a in busy_now if len(self.busy[a]) >= OPEN_BUSY and t - self.busy[a][0][0] >= OPEN_SPAN]
        opening.sort(key=self.recent_bytes)

        say, late = None, 0.0
        if self.app is None:
            if opening:
                gap = t - self.last_busy if self.last_busy is not None else 1e9
                say = self.open(t, opening[-1], gap, local)
        else:
            gap = t - self.last_busy
            if self.app in busy_now and gap >= REOPEN_GAP:
                self.resumed = (t, gap)
            if self.resumed and t - self.resumed[0] > OPEN_WINDOW:
                self.resumed = None
                # no reopen: you were there all along, if this was more than one lone background burst
                if self.bursts <= 1:
                    self.pending = 0.0
            if opening and opening[-1] != self.app and \
                    self.recent_bytes(opening[-1]) > 3 * self.recent_bytes(self.app):
                say = self.open(t, opening[-1], None, local)   # switched apps: the session goes on
            elif gap > self.s["hold"] and self.app not in busy_now:
                say = self.close(t)
        seen = self.app is not None and self.app in busy_now
        if seen:
            self.last_busy = t

        # the meter
        before, self.counted = self.mood, None
        if self.app is None:
            self.meter = max(0.0, self.meter - self.s["cool"] * dt * self.speed / 60)
        else:
            if seen:
                gap, self.counted_to = t - self.counted_to, t
                if gap > GAP_MAX:
                    gap = 0.0
                if self.resumed and self.resumed[0] == t:   # wait and see if this goes on
                    late, self.pending, self.bursts, gap = self.pending, gap, 0, 0.0
                elif self.bursts >= 1 or not self.resumed:   # it did
                    late, self.pending = self.pending, 0.0
                late += gap
                self.bursts += 1
            if late:
                self.meter = min(self.s["furious"] + METER_OVER, self.meter + late * self.speed / 60)
                self.session_s += late * self.speed
                self.today_s += late
                self.counted = self.app, late
                self.sess[self.app] += late
                self.sess["speed"] = max(self.sess["speed"], self.speed)
        self.mood = self.mood_of(self.meter)
        self.peak = max(self.peak, self.mood) if self.app else 0
        if self.mood != before:
            self.events.append(("mood", t, self.mood))

        # lines while scrolling
        if self.counted:
            if self.mood > before:
                self.next_nag = t + self.nag_s()
                if self.mood == 3:
                    say = None                      # the firmware yells by itself when she turns furious
                    self.quiet_until = t + QUIET
                elif say is None and t >= self.quiet_until:
                    say = self.nag()
            elif say is None and t >= self.quiet_until:
                if self.session_s >= LONGSCROLL and not self.long_said:
                    self.long_said = True
                    say = "longscroll"
                elif self.mood > 0 and t >= self.next_nag:
                    self.next_nag = t + self.nag_s()
                    say = self.nag()
        if say:
            self.quiet_until = t + QUIET
        return say

    def recent_bytes(self, app):
        return sum(b for _, b in self.busy[app])

    def nag(self):
        lines = NAGS[self.mood] + (NAGS_IG.get(self.mood, []) if self.app == IG else [])
        return self.pick(f"nag{self.mood}", lines)

    def open(self, t, app, gap, local):
        """The app was opened (gap: seconds since the last traffic; None: switched from the other app)."""
        new = self.app is None
        goes_on = new and app == self.was and gap is not None and gap <= self.s["hold"]   # the server restarted
        self.was = None
        self.app, self.last_busy = app, t
        if gap is not None:        # opened a little before it was noticed; a switch just goes on
            self.counted_to = max(self.counted_to or 0, self.busy[app][0][0])
        if new:
            self.session_s, self.long_said, self.peak = 0, False, 0
            self.next_nag = t + self.s["nag1"]
            self.sess = {"start": t, IG: 0.0, TT: 0.0, "opens": 0, "speed": 1}
        if goes_on:
            return None
        self.opens += 1
        self.sess["opens"] += 1
        self.events.append(("open", t, app))
        over = self.opens - self.s["free_opens"]
        if over > 0 and new:       # not for a quick return or a switch: that session is still running
            self.meter += min(self.s["open_cost"] * over, OPEN_COST_MAX)

        if t < self.quiet_until:
            return None
        if NIGHT[0] <= local.hour < NIGHT[1] and self.once_today("latenight"):
            say = "latenight"
        elif app == IG and MORNING[0] <= local.hour < MORNING[1] and self.opens == 1:
            say = "morning"
        elif gap is not None and REOPEN1[0] <= gap <= REOPEN1[1]:
            say = self.pick("reopen", ["reopen1", "reopen2"])
        elif gap is not None and gap <= REOPEN2:
            say = "reopen2"
        elif t - self.last_open_line >= OPEN_LINE_EVERY or gap is None:
            say = self.pick("open" + app, (OPEN_AGAIN if self.opens > 1 else OPEN_LINES)[app])
        else:
            return None
        self.last_open_line = t
        return say

    def session_event(self):
        return "session", dict(self.sess, end=self.last_busy, peak=self.peak)

    def close(self, t):
        self.events.append(self.session_event())
        peak, self.app, self.resumed, self.pending = self.peak, None, None, 0.0
        if self.mood > 0:   # relief: one mood down at once, the rest fades
            self.meter = min(self.meter, self.moods_at()[self.mood - 1] - 0.01)
        if peak >= 1 and t >= self.quiet_until:   # you had annoyed her
            return self.pick("stopped", STOPPED_ANGRY if peak >= 2 else STOPPED)
        return None
