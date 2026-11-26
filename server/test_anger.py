"""python server/test_anger.py"""

import csv
import datetime as dt
import random
import unittest
from pathlib import Path

import anger
from anger import IG, TT, Anger
from store import Store

# kB in each busy second of a real recording (Instagram, then TikTok on another device)
REAL_IG = {18: 274, 19: 1140, 20: 6446, 21: 16781, 22: 11713, 25: 1056, 26: 1093, 32: 44, 35: 62, 51: 29, 52: 8630,
           59: 247, 61: 366, 62: 73, 86: 3102, 88: 28, 92: 29, 96: 30, 100: 28, 104: 30, 106: 3058, 107: 3003, 108: 2750}
REAL_TT = {100: 27, 101: 113, 103: 1708, 104: 70, 105: 5793, 106: 32546, 107: 31005, 108: 18695, 109: 5242, 110: 1829,
           111: 3504, 112: 5057, 113: 2524, 114: 268, 118: 2554, 119: 119, 120: 80, 130: 538, 131: 664, 144: 976,
           145: 646, 149: 1256, 157: 1291, 162: 505, 170: 2402, 171: 388}

# a real Reels scroll of 3 minutes, timed with a stopwatch: opened at 0, left at about 180
REAL_REELS = {0: 880, 1: 1639, 2: 416, 6: 1364, 7: 6650, 8: 732, 10: 1065, 11: 5350, 13: 476, 15: 762, 16: 724,
              18: 55, 20: 1290, 22: 718, 24: 233, 25: 392, 26: 3252, 28: 1644, 30: 1128, 32: 231, 35: 855, 36: 505,
              37: 501, 38: 694, 40: 272, 42: 697, 44: 360, 50: 133, 52: 120, 54: 970, 57: 533, 59: 511, 61: 303,
              63: 1961, 66: 2008, 69: 1254, 70: 338, 71: 619, 72: 696, 73: 1192, 75: 963, 76: 2284, 78: 8230,
              79: 2539, 82: 99, 83: 1473, 87: 89, 88: 2269, 89: 3929, 94: 658, 95: 1245, 99: 592, 100: 907,
              104: 254, 105: 1390, 109: 260, 110: 1718, 114: 132, 115: 2827, 118: 80, 119: 27, 120: 3140, 121: 60,
              123: 88, 125: 3157, 128: 77, 129: 667, 130: 2198, 133: 74, 135: 2195, 136: 410, 138: 73, 139: 328,
              140: 2023, 143: 70, 144: 170, 145: 2383, 148: 68, 149: 47, 150: 2098, 153: 68, 155: 2259, 158: 70,
              159: 45, 160: 2417, 163: 72, 164: 27, 165: 2229, 168: 70, 170: 2466, 173: 69, 174: 231, 175: 3998,
              180: 42}

# a real background burst: the app was not opened (the reason for OPEN_SPAN)
REAL_FALSE = {100: 21, 101: 333, 102: 699, 103: 2172}


# a real session with pauses of 29 and 37 s inside it: the app was never closed
REAL_PAUSE = {2: 5, 3: 828, 4: 1626, 5: 767, 6: 1273, 7: 3333, 8: 6866, 9: 2266, 10: 2582, 13: 897, 18: 116, 28: 3392,
             29: 2225, 35: 53, 36: 337, 54: 233, 68: 172, 69: 219, 80: 360, 109: 728, 113: 172, 114: 2198, 117: 1928,
             121: 2057, 123: 13, 126: 1718, 127: 1838, 128: 1934, 133: 1733, 134: 721, 171: 1455, 176: 1848, 177: 189,
             181: 1657, 186: 2281, 191: 2449, 192: 594, 197: 3116, 223: 1833, 224: 48}


class Sim:
    def __init__(self, hour=14, seed=1):
        self.a = Anger(random.Random(seed))
        self.t = 0
        self.start = dt.datetime(2026, 1, 14, hour)
        self.log = []      # (t, clip)
        self.moods = [(0, 0)]

    def tick(self, down=None):
        say = self.a.step(self.t, down or {}, self.start + dt.timedelta(seconds=self.t))
        if say:
            self.log.append((self.t, say))
        if self.a.mood != self.moods[-1][1]:
            self.moods.append((self.t, self.a.mood))
        self.t += 1

    def idle(self, s):
        for _ in range(s):
            self.tick()

    def scroll(self, s, app=IG):
        """like the real thing: a big opening, then a burst every 20 s"""
        for i in range(s):
            self.tick({app: 2_000_000 if i < 8 or i % 20 == 0 else 300})

    def saved(self):
        return __import__("json").loads(__import__("json").dumps(self.a.save()))   # as in anger.json

    def said(self):
        return [c for _, c in self.log]


class Detection(unittest.TestCase):
    def test_idle_and_noise(self):
        s = Sim()
        for i in range(7200):
            s.tick({IG: 8000, TT: 3000})   # steady chatter
        self.assertEqual((s.a.app, s.a.mood, s.log, s.a.opens), (None, 0, [], 0))

    def test_background_burst_is_not_an_open(self):
        s = Sim()
        for _ in range(20):
            for _ in range(3):
                s.tick({IG: 3_000_000})
            s.idle(180)
        self.assertEqual((s.a.opens, s.log), (0, []))

    def test_real_false_open(self):
        s = Sim()
        for i in range(300):
            s.tick({IG: 1000 * REAL_FALSE.get(i, 0)})
        self.assertEqual((s.a.opens, s.a.today_s, s.log), (0, 0, []))

    def test_real_openings_are_noticed_soon(self):
        for kb, app in (REAL_IG, IG), (REAL_REELS, IG), ({t: k for t, k in REAL_TT.items() if t > 100}, TT):
            s = Sim()
            start = min(kb)
            for i in range(start + 9):
                s.tick({app: 1000 * kb.get(i, 0)})
            self.assertEqual((s.a.app, s.a.opens), (app, 1))

    def test_real_trace(self):
        s = Sim()
        apps = {}
        for i in range(400):
            s.tick({IG: 1000 * REAL_IG.get(i, 0), TT: 1000 * REAL_TT.get(i, 0)})
            apps[i] = s.a.app
        self.assertIsNone(apps[17])
        self.assertTrue(all(apps[i] == IG for i in range(25, 100)), "Instagram from 8 s after opening, no gaps")
        self.assertTrue(all(apps[i] == TT for i in range(106, 225)), "switches to TikTok, stays")
        self.assertIsNone(apps[235])
        self.assertEqual(s.a.opens, 2)
        self.assertTrue(s.said()[0] in anger.OPEN_LINES[IG])
        self.assertIn(s.a.last_line["opentiktok"], anger.OPEN_AGAIN[TT])
        self.assertFalse({"reopen1", "reopen2"} & set(s.said()), "a pause while scrolling is no reopen")

    def test_pause_inside_a_session_is_no_reopen(self):
        s = Sim()
        s.scroll(45)
        s.idle(40)
        s.scroll(30)
        self.assertEqual(s.a.opens, 1)
        self.assertFalse({"reopen1", "reopen2"} & set(s.said()))
        self.assertAlmostEqual(s.a.today_s, 105, delta=2)   # the last burst is at 105, and the gap counts

    def test_real_pause(self):
        s = Sim()
        for i in range(300):
            s.tick({IG: 1000 * REAL_PAUSE.get(i, 0)})
        self.assertEqual(s.a.opens, 1)
        self.assertFalse({"reopen1", "reopen2"} & set(s.said()))

    def test_reopen_a_minute_after_closing(self):
        s = Sim()
        s.scroll(45)
        s.idle(85)
        self.assertIsNone(s.a.app)
        s.scroll(10)
        self.assertEqual(s.a.opens, 2)
        self.assertIn(s.said()[-1], ("reopen1", "reopen2"))

    def test_reopen_after_closing(self):
        s = Sim()
        s.scroll(45)
        s.idle(150)
        self.assertIsNone(s.a.app)
        s.scroll(10)
        self.assertEqual(s.said()[-1], "reopen2")

    def test_single_burst_after_long_pause_is_no_reopen(self):
        s = Sim()
        s.scroll(41)
        s.idle(45)
        s.tick({IG: 5_000_000})
        s.idle(20)
        self.assertEqual(s.a.opens, 1)

    def test_clock_jump(self):
        s = Sim()
        s.scroll(30)
        s.t += 3600
        s.scroll(10)
        self.assertLess(s.a.meter, 1.1)


    def test_clock_set_back(self):
        a, b = Sim(), Sim()
        a.scroll(60)
        b.scroll(60)
        b.t -= 3600
        b.start += dt.timedelta(seconds=3600)
        a.scroll(60)
        b.scroll(60)
        self.assertEqual((a.a.opens, a.a.mood), (b.a.opens, b.a.mood))
        self.assertAlmostEqual(a.a.today_s, b.a.today_s, delta=2)
        self.assertAlmostEqual(a.a.meter, b.a.meter, delta=.05)


class Counting(unittest.TestCase):
    def play(self, kb, until, **settings):
        s = Sim()
        s.a.s = anger.check_settings(settings)
        for i in range(until):
            s.tick({IG: 1000 * kb.get(i, 0)})
        return s

    def test_real_three_minutes(self):
        for settings, annoyed_at in (({}, 60), ({"annoyed": 2}, 120)):
            s = self.play(REAL_REELS, 300, **settings)
            self.assertEqual(s.a.opens, 1)
            self.assertAlmostEqual(s.a.today_s, 180, delta=5)
            self.assertAlmostEqual(next(t for t, m in s.moods if m == 1), annoyed_at, delta=8)
            after = [(t, c) for t, c in s.log if t > 181]
            self.assertEqual(len(after), 1, "only the praise after stopping")
            self.assertIn(after[0][1], anger.STOPPED)
            self.assertAlmostEqual(after[0][0], 241, delta=3)

    def test_stopping_anywhere_in_it(self):
        for stop in range(20, 181, 5):
            s = self.play({t: kb for t, kb in REAL_REELS.items() if t <= stop}, stop + 120)
            self.assertAlmostEqual(s.a.today_s, stop, delta=8)
            self.assertFalse([c for t, c in s.log if stop < t and c not in anger.STOPPED], "nothing but praise")

    def test_long_quiet_gap_counts_when_it_goes_on(self):
        kb = {0: 900, 1: 900, 2: 900, 3: 900, 10: 900, 50: 900, 55: 30, 75: 900, 100: 900, 125: 900}
        s = self.play(kb, 130)
        self.assertEqual(s.a.opens, 1)
        self.assertAlmostEqual(s.a.today_s, 125, delta=1)

    def test_gap_after_closing_does_not_count(self):
        kb = {0: 900, 1: 900, 2: 900, 3: 900, 10: 900, 75: 900, 76: 900, 77: 900, 78: 900, 85: 900}
        s = self.play(kb, 90)
        self.assertEqual(s.a.opens, 2)
        self.assertAlmostEqual(s.a.today_s, 20, delta=1)

    def test_gap_counts_even_if_you_stop_right_after(self):
        s = self.play({0: 900, 1: 900, 2: 900, 3: 900, 10: 900, 20: 900, 60: 900, 65: 900}, 200)
        self.assertAlmostEqual(s.a.today_s, 65, delta=1)

    def test_lone_burst_after_leaving_does_not_count(self):
        s = self.play({0: 900, 1: 900, 2: 900, 3: 900, 10: 900, 60: 118}, 200)
        self.assertAlmostEqual(s.a.today_s, 10, delta=1)

    def test_background_tiktok_does_not_keep_instagram_going(self):
        s = Sim()
        s.scroll(41)
        for i in range(90):
            s.tick({TT: 27_000 if i == 30 else 0})
        self.assertIsNone(s.a.app)


class Mood(unittest.TestCase):
    def test_timeline(self):
        s = Sim()
        s.scroll(660)
        when = {m: t for t, m in s.moods}
        self.assertAlmostEqual(when[1], 60, delta=10)
        self.assertAlmostEqual(when[2], 300, delta=10)
        self.assertAlmostEqual(when[3], 600, delta=10)
        s.idle(62)
        self.assertEqual(s.a.mood, 2, "one mood down when you stop")
        self.assertIn(s.said()[-1], anger.STOPPED_ANGRY)
        s.idle(300)
        self.assertEqual(s.a.mood, 0)

    def test_stopping_while_annoyed(self):
        for seed in range(20):
            s = Sim(seed=seed)
            s.scroll(120)
            s.idle(120)
            self.assertIn(s.said()[-1], anger.STOPPED)
            self.assertEqual(s.a.mood, 0)

    def test_stopping_before_annoyed_is_silent(self):
        s = Sim()
        s.scroll(40)
        s.idle(120)
        self.assertEqual(len(s.log), 1)
        self.assertIn(s.said()[0], anger.OPEN_LINES[IG])

    def test_silent_when_turning_furious(self):
        s = Sim()
        s.scroll(660)
        t3 = next(t for t, m in s.moods if m == 3)
        self.assertFalse([c for t, c in s.log if 0 <= t - t3 < anger.QUIET], "the firmware yells there")

    def test_lines_never_overlap_and_dont_repeat(self):
        s = Sim()
        s.scroll(3600)
        for (a, x), (b, y) in zip(s.log, s.log[1:]):
            self.assertGreaterEqual(b - a, anger.QUIET)
            self.assertNotEqual(x, y)
        self.assertEqual(s.said().count("longscroll"), 1)
        self.assertAlmostEqual(next(t for t, c in s.log if c == "longscroll"), 1800, delta=60)

    def test_instagram_lines_only_for_instagram(self):
        for seed in range(20):
            s = Sim(seed=seed)
            s.scroll(1500, TT)
            self.assertFalse({"annoyed1", "annoyed5", "annoyed6", "open3", "morning"} & set(s.said()))

    def test_many_opens_cost(self):
        s = Sim()
        for _ in range(12):
            s.scroll(20)
            s.idle(600)
        self.assertEqual(s.a.opens, 12)
        s.scroll(20)
        self.assertGreaterEqual(s.a.mood, 1, "annoyed at once on the 13th open")

    def test_speed(self):
        s = Sim()
        s.a.speed = 10
        s.scroll(66)
        self.assertEqual(s.a.mood, 3)


class Settings(unittest.TestCase):
    def test_thresholds(self):
        s = Sim()
        s.a.s = anger.check_settings({"annoyed": 2, "angry": 3, "furious": 4})
        s.scroll(300)
        when = {m: t for t, m in s.moods}
        for mood, at in ((1, 120), (2, 180), (3, 240)):
            self.assertAlmostEqual(when[mood], at, delta=5)

    def test_bad_settings(self):
        for d in ({"annoyed": 6}, {"furious": 5}, {"hold": 5}, {"nope": 1}, {"annoyed": "1"}, {"angry": True},
                  {"cool": float("nan")}, {"cool": None}):
            with self.assertRaises(ValueError, msg=d):
                anger.check_settings(d)

    def test_events(self):
        s = Sim()
        s.scroll(120)
        s.idle(100)
        kinds = [e[0] for e in s.a.events]
        self.assertEqual(kinds, ["open", "mood", "session", "mood"])
        sess = s.a.events[2][1]
        self.assertAlmostEqual(sess[IG], 120, delta=20)
        self.assertEqual((sess[TT], sess["peak"], sess["opens"], sess["speed"]), (0, 1, 1, 1))
        self.assertLess(sess["start"], sess["end"])


class Day(unittest.TestCase):
    def test_morning_then_not_again(self):
        s = Sim(hour=7)
        s.scroll(20)
        s.idle(900)
        s.scroll(20)
        self.assertEqual(s.said()[0], "morning")
        self.assertEqual(s.said().count("morning"), 1)

    def test_latenight_once_and_day_starts_at_five(self):
        s = Sim(hour=2)
        s.scroll(20)
        s.idle(900)
        s.scroll(20)
        self.assertEqual(s.said()[0], "latenight")
        self.assertEqual(s.said().count("latenight"), 1)
        s.idle(3 * 3600)
        self.assertEqual(s.a.opens, 0)

    def test_save_load(self):
        s = Sim()
        s.scroll(400)
        b = Anger()
        b.load(s.a.save())
        self.assertEqual((b.mood, b.opens, b.day), (s.a.mood, s.a.opens, s.a.day))

    def test_restart_while_scrolling_is_no_new_open(self):
        s = Sim()
        s.scroll(400)
        opens, mood, said = s.a.opens, s.a.mood, len(s.log)
        saved = s.saved()
        s.a = Anger(random.Random(2))
        s.a.load(saved)
        s.t += 5
        s.scroll(30)
        self.assertEqual((s.a.app, s.a.opens, s.a.mood, len(s.log)), (IG, opens, mood, said))

    def test_calms_down_while_off(self):
        s = Sim()
        s.scroll(700)
        self.assertEqual(s.a.mood, 3)
        meter = s.a.meter
        for off, left in ((60, meter - s.a.s["cool"]), (8 * 3600, 0.0), (-3600, meter)):
            b = Anger()
            b.load(s.a.save())
            b.step(s.a.t + off, {}, s.start + dt.timedelta(seconds=s.t))
            self.assertAlmostEqual(b.meter, left, delta=0.05)
            self.assertEqual(b.mood, b.mood_of(b.meter))


class Lines(unittest.TestCase):
    def test_every_line_exists(self):
        path = Path(__file__).resolve().parent.parent / "voice" / "lines.tsv"
        with path.open(encoding="utf-8") as f:
            ids = {r["id"] for r in csv.DictReader(f, delimiter=chr(9))}
        used = set(anger.STOPPED_ANGRY) | {"longscroll", "latenight", "morning", "reopen1", "reopen2"}
        for d in (anger.OPEN_LINES, anger.OPEN_AGAIN, anger.NAGS, anger.NAGS_IG):
            for lines in d.values():
                used |= set(lines)
        self.assertEqual(used - ids, set())
        self.assertEqual(ids - used, {"boot"}, "every line is used (the firmware says boot)")


class History(unittest.TestCase):
    def run_into(self, store, s, base, what):
        for f in what:
            n = s.t
            tick = s.tick

            def recording(down=None):
                tick(down)
                events = [(e[0], base + e[1], e[2]) if e[0] != "session"
                          else ("session", {**e[1], "start": base + e[1]["start"], "end": base + e[1]["end"]}) for e in s.a.events]
                s.a.events = []
                store.add(base + s.t - 1, s.a.counted, events)
            s.tick = recording
            f()
            s.tick = tick
            self.assertGreater(s.t, n)

    def test_a_day(self):
        tz = dt.timezone(dt.timedelta(hours=1))
        base = dt.datetime(2026, 1, 14, 14, 0, tzinfo=tz).timestamp()
        store, s = Store(":memory:", tz), Sim()
        self.run_into(store, s, base, [lambda: s.scroll(720), lambda: s.idle(600), lambda: s.scroll(120, TT), lambda: s.idle(300)])
        out = store.stats(base + s.t)
        day = out["days"][-1]
        self.assertEqual((day["date"], day["opens"], day["furious"], out["days_seen"]), ("2026-01-14", 2, 1, 1))
        self.assertAlmostEqual(day[IG], 12, delta=1)
        self.assertAlmostEqual(day[TT], 2, delta=1)
        self.assertAlmostEqual(day["longest"], 12, delta=1)
        self.assertAlmostEqual(sum(out["hours"]), day[IG] + day[TT], delta=.1)
        self.assertEqual([x["peak"] for x in out["sessions"]][-1], 3)
        self.assertEqual(len(out["sessions"]), 2)

    def test_the_day_starts_at_five(self):
        tz = dt.timezone(dt.timedelta(hours=1))
        store = Store(":memory:", tz)
        at = lambda d, h: dt.datetime(2026, 1, d, h, 30, tzinfo=tz).timestamp()
        for d, h in ((14, 23), (15, 4), (15, 5)):
            store.add(at(d, h), (IG, 60), [("open", at(d, h), IG)])
        days = store.stats(at(15, 12))["days"]
        self.assertEqual([(d["date"], d[IG], d["opens"]) for d in days[-2:]], [("2026-01-14", 2, 2), ("2026-01-15", 1, 1)])


if __name__ == "__main__":
    unittest.main()
