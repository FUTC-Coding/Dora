"""Turn DORA's lines into voice clips, and how her face performs them, for the firmware.

One clip per line in voice/lines.tsv, named by its id:
  - voice/clips/<id>.wav (or .mp3 .m4a .flac .ogg) if you recorded it;
  - otherwise DORA's default voice, voice/default/<id>.flac, if it says the line's current text;
  - otherwise the line is spoken by your computer's voice: Windows and macOS have one built in, on Linux
    install espeak-ng.

Every clip is converted to 16 kHz 16-bit mono (ffmpeg), made louder for the small speaker, and written to
firmware/main/clips/<id>.pcm, with the tables the firmware plays from in firmware/main/clips.c. The firmware
uses those if they exist, else the default voice that comes ready-made in firmware/main/default/.

Face cues come from voice/cues.tsv: per line the mood DORA shows while saying it, and cues like
"eyeroll@Okay; furious@what; steam@fuck:3". Each cue is <what>@<anchor>[+/-seconds][:duration]:
  what      an expression (eyeroll sideeye squint wide smug sigh tilt lean sweat vein steam)
            or a mood (happy annoyed angry furious) to switch to from there on;
  anchor    "start", "end", or a word of the line ("no#2" = its second "no"). When the word is spoken is
            estimated from where it stands in the line; nudge it with +0.3 or -0.3 if it's off;
  duration  seconds; by default a pose lasts until the next pose (at most 4 s) and an overlay 2.5 s.
After the clip DORA goes back to the mood the server wants.

Mouth shapes come from Rhubarb Lip Sync (github.com/DanielSWolf/rhubarb-lip-sync), if it is in your PATH or
unpacked anywhere in tools/rhubarb/. Without it the mouth follows the loudness, which also looks fine.

Usage:  python tools/make_clips.py        needs Python 3.9+ and ffmpeg in your PATH
Then build and flash the firmware. To go back to the default voice, delete firmware/main/clips.c.

        python tools/make_clips.py --default
remakes firmware/main/default/ from voice/default/ only (after tools/default_voice.py).
"""

import array
import concurrent.futures
import csv
import hashlib
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINES = ROOT / "voice" / "lines.tsv"
CUES = ROOT / "voice" / "cues.tsv"
SRC_DIR = ROOT / "voice" / "clips"
DEFAULT_DIR = ROOT / "voice" / "default"
DEFAULT_TEXTS = DEFAULT_DIR / "texts.tsv"   # what each default clip says
OUT_DIR = ROOT / "firmware" / "main" / "clips"
TABLE = ROOT / "firmware" / "main" / "clips.c"
CMAKE = ROOT / "firmware" / "main" / "CMakeLists.txt"
MOUTH_CACHE = ROOT / "tools" / ".cache" / "rhubarb"
PARTITION = 12 * 1024 * 1024   # the app partition (firmware/partitions.csv) ...
CODE = 2 * 1024 * 1024         # ... and roughly what the code takes of it

RATE = 16000
PEAK = 0.80   # fraction of full scale; the onboard speaker distorts near 1.0
DRIVE = 1.5   # tanh soft-compression; >1 makes speech louder on average

AUDIO = [".wav", ".mp3", ".m4a", ".flac", ".ogg"]
MOODS = ["happy", "annoyed", "angry", "furious"]
POSES = ["eyeroll", "sideeye", "squint", "wide", "smug", "sigh", "tilt", "lean"]
OVERLAYS = ["sweat", "vein", "steam"]
POSE_MAX, OVERLAY_S, END_HOLD = 4.0, 2.5, 0.4

SAPI = r"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.Rate = 2
$s.SetOutputToWaveFile($env:DORA_OUT)
$s.Speak([IO.File]::ReadAllText($env:DORA_TEXT, [Text.Encoding]::UTF8))
$s.Dispose()
"""


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def rhubarb():
    exe = shutil.which("rhubarb")
    if exe:
        return exe
    name = "rhubarb.exe" if os.name == "nt" else "rhubarb"
    found = [p for p in (ROOT / "tools" / "rhubarb").rglob(name) if p.is_file()]
    return str(found[0]) if found else None


def decode(path):
    """Any audio file -> 16 kHz 16-bit mono PCM. A 100 Hz high-pass drops rumble the small speaker can't
    play anyway, so the loudness goes into the voice."""
    return subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-af", "highpass=f=100", "-ac", "1",
                           "-ar", str(RATE), "-f", "s16le", "-"], capture_output=True, check=True).stdout


def computer_voice(text):
    with tempfile.TemporaryDirectory() as tmp:
        out, src = Path(tmp) / "out.wav", Path(tmp) / "line.txt"
        src.write_text(text, encoding="utf-8")
        if os.name == "nt":
            subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", SAPI], check=True, capture_output=True,
                           env={**os.environ, "DORA_OUT": str(out), "DORA_TEXT": str(src)})
        elif sys.platform == "darwin":
            subprocess.run(["say", "-f", str(src), "--data-format=LEI16@16000", "-o", str(out)], check=True, capture_output=True)
        elif shutil.which("espeak-ng"):
            subprocess.run(["espeak-ng", "-f", str(src), "-w", str(out)], check=True, capture_output=True)
        else:
            raise SystemExit("no recording and no computer voice: install espeak-ng, or record the lines into voice/clips/")
        return decode(out)


def loudness_boost(pcm):
    s = array.array("h", pcm)
    peak = max((abs(v) for v in s), default=0) / 32767.0
    if peak < 1e-4:
        return pcm
    norm = PEAK / peak
    comp = [math.tanh(v / 32767.0 * norm * DRIVE) for v in s]
    scale = PEAK / max(abs(v) for v in comp) * 32767.0
    return array.array("h", (int(v * scale) for v in comp)).tobytes()


def trim_silence(pcm, threshold=300):
    s = array.array("h", pcm)
    loud = [i for i, v in enumerate(s) if abs(v) > threshold]
    if not loud:
        return pcm
    pad = RATE // 50  # keep 20 ms around the sound
    return s[max(loud[0] - pad, 0):loud[-1] + pad].tobytes()


def mouth_track(exe, name, text, pcm):
    """[(ms, shape)] from Rhubarb for this clip. Cached by clip content."""
    if not exe:
        return []
    key = hashlib.sha256(pcm + text.encode("utf-8")).hexdigest()[:16]
    cached = MOUTH_CACHE / f"{name}.{key}.tsv"
    if not cached.exists():
        MOUTH_CACHE.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            wav, dialog = Path(tmp) / "clip.wav", Path(tmp) / "dialog.txt"
            with wave.open(str(wav), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes(pcm)
            dialog.write_text(text, encoding="utf-8")
            part = cached.with_suffix(".part")
            r = subprocess.run([exe, "-q", "-f", "tsv", "--extendedShapes", "GHX", "-d", str(dialog), "-o", str(part), str(wav)],
                               capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f"{name}: rhubarb failed: {r.stderr.strip()}")
        part.replace(cached)
        for old in MOUTH_CACHE.glob(f"{name}.*.tsv"):
            if old != cached:
                old.unlink()
    track = []
    for line in cached.read_text(encoding="utf-8").splitlines():
        if line.strip():
            t, shape = line.split()
            if not track or track[-1][1] != shape:
                track.append((round(float(t) * 1000), shape))
    return track


def word_times(text, length):
    """[(seconds, word)], assuming the line is spoken at an even pace; a pause after . ! ? counts as 4 letters,
    after a comma as 2."""
    words, at = [], 0
    for m in re.finditer(r"[A-Za-z0-9']+|[.!?]+|,", text):
        tok = m.group()
        if tok[0] in ".!?,":
            at += 2 if tok == "," else 4
        else:
            words.append((at, re.sub(r"[^a-z0-9]", "", tok.lower())))
            at += len(tok) + 1
    end = max(at - (4 if text.rstrip()[-1:] in ".!?" else 0), 1)
    return [(min(pos / end, 1) * length, w) for pos, w in words]


def resolve_cues(name, spec, words, length):
    """Cue spec -> [(t_ms, kind, value, dur_ms)] in clip time; kind "mood" or "expr"."""
    def at(anchor):
        m = re.fullmatch(r"([^+\-#]+)(?:#(\d+))?([+-][\d.]+)?", anchor.strip())
        if not m:
            raise SystemExit(f"{name}: bad anchor \"{anchor}\"")
        word, nth, shift = m.group(1).lower(), int(m.group(2) or 1), float(m.group(3) or 0)
        if word == "start":
            t = 0.0
        elif word == "end":
            t = length - END_HOLD
        else:
            hits = [t for t, w in words if w == re.sub(r"[^a-z0-9]", "", word)]
            if not 1 <= nth <= len(hits):
                print(f"  warning {name}: no word \"{word}\" (#{nth}) in the line; cue placed at the start")
                t = 0.0
            else:
                t = hits[nth - 1]
        return min(max(t + shift, 0), length)

    cues = []
    for item in filter(None, (x.strip() for x in spec.split(";"))):
        m = re.fullmatch(r"(\w+)@([^:]+)(?::([\d.]+))?", item)
        if not m or m.group(1) not in MOODS + POSES + OVERLAYS:
            raise SystemExit(f"{name}: bad cue \"{item}\" (expressions: {' '.join(POSES + OVERLAYS)}; moods: {' '.join(MOODS)})")
        dur = float(m.group(3)) if m.group(3) else None
        if dur is not None and dur > 60:
            raise SystemExit(f"{name}: \"{item}\" lasts more than a minute")
        cues.append([m.group(1), at(m.group(2)), dur])
    cues.sort(key=lambda c: c[1])
    out = []
    for i, (what, t, dur) in enumerate(cues):
        if what in MOODS:
            out.append((t, "mood", what, 0))
            continue
        if dur is None:
            if what in OVERLAYS:
                dur = OVERLAY_S
            else:
                nxt = next((c[1] for c in cues[i + 1:] if c[0] in POSES), length + END_HOLD)
                dur = min(max(nxt - t, 0.3), POSE_MAX)
        out.append((t, "expr", what, dur))
    return [(round(t * 1000), k, v, round(d * 1000)) for t, k, v, d in out]


def table(clips):
    """firmware/main/clips.c. clips: [(id, mood, cues, mouth track)]"""
    c = ["// Made by tools/make_clips.py from voice/lines.tsv and voice/cues.tsv. Do not edit.",
         "#include <string.h>", '#include "clips.h"', ""]
    for name, *_ in clips:
        c.append(f'extern const uint8_t {name}_start[] asm("_binary_{name}_pcm_start");')
        c.append(f'extern const uint8_t {name}_end[] asm("_binary_{name}_pcm_end");')
    c.append("")
    for name, _, cues, mouth in clips:
        if cues:
            c.append(f"static const cue_t {name}_cues[] = {{")
            c += [f"    {{ {t:5d}, {d:4d}, {'CUE_MOOD' if k == 'mood' else 'CUE_EXPR'}, "
                  f"{'MOOD_' if k == 'mood' else 'EXPR_'}{v.upper()} }}," for t, k, v, d in cues]
            c.append("};")
        if mouth:
            c.append(f"static const mouth_cue_t {name}_mouth[] = {{")
            c += [f"    {{ {t:5d}, '{shape}' }}," for t, shape in mouth]
            c.append("};")
    c += ["", "const clip_t CLIPS[] = {"]
    for name, mood, cues, mouth in clips:
        cue_ref = f"{name}_cues, {len(cues)}" if cues else "NULL, 0"
        mouth_ref = f"{name}_mouth, {len(mouth)}" if mouth else "NULL, 0"
        c.append(f'    {{ "{name}", {name}_start, {name}_end, MOOD_{mood.upper()}, {cue_ref}, {mouth_ref} }},')
    c += ["};", "const int CLIPS_COUNT = sizeof CLIPS / sizeof CLIPS[0];", "",
          "const clip_t *clip_find(const char *name)", "{",
          "    for (int i = 0; i < CLIPS_COUNT; i++)",
          "        if (strcmp(CLIPS[i].name, name) == 0) return &CLIPS[i];",
          "    return NULL;", "}", ""]
    return "\n".join(c)


def main():
    global OUT_DIR, TABLE
    shipped = sys.argv[1:] == ["--default"]
    if sys.argv[1:] and not shipped:
        raise SystemExit(__doc__)
    if shipped:
        OUT_DIR, TABLE = ROOT / "firmware" / "main" / "default" / "clips", ROOT / "firmware" / "main" / "default" / "clips.c"
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg not found: install it and make sure it's in your PATH")
    lines = {r["id"]: r["line"] for r in read_tsv(LINES)}
    said = {r["id"]: r["line"] for r in read_tsv(DEFAULT_TEXTS)} if DEFAULT_TEXTS.exists() else {}
    cue_rows = {r["id"]: r for r in read_tsv(CUES)}
    for name in lines:
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,30}", name):
            raise SystemExit(f"{LINES.name}: bad id \"{name}\" (a-z, 0-9 and _, at most 31, starting with a letter)")
    def source(name):
        own = None if shipped else next((p for p in (SRC_DIR / (name + ext) for ext in AUDIO) if p.exists()), None)
        default = DEFAULT_DIR / f"{name}.flac"
        if own or (default.exists() and said.get(name) == lines[name]):
            return own or default
        if shipped:
            raise SystemExit(f"{name}: voice/default/{name}.flac is missing or says something else: run tools/default_voice.py")
        return None

    def make(name):
        src = source(name)
        pcm = loudness_boost(trim_silence(decode(src) if src else computer_voice(lines[name])))
        if not pcm:
            raise SystemExit(f"{name}: the clip is empty")
        if len(pcm) > 60 * RATE * 2:
            raise SystemExit(f"{name}: longer than a minute")
        return pcm, src

    exe = rhubarb()
    if not exe:
        print("note: no Rhubarb Lip Sync found, the mouth will follow the loudness")
    clips, total, kinds = [], 0, {}
    with concurrent.futures.ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        made = dict(zip(lines, pool.map(make, lines)))
        mouths = dict(zip(lines, pool.map(lambda n: mouth_track(exe, n, lines[n], made[n][0]), lines)))
    for name, text in lines.items():
        pcm, src = made[name]
        length = len(pcm) / 2 / RATE
        row = cue_rows.get(name)
        if not row:
            print(f"  note {name}: no row in {CUES.name}, plays as annoyed without cues")
            row = {"mood": "annoyed", "cues": ""}
        if row["mood"] not in MOODS:
            raise SystemExit(f"{name}: unknown mood \"{row['mood']}\" in {CUES.name}")
        cues = resolve_cues(name, row["cues"] or "", word_times(text, length), length)
        clips.append((name, row["mood"], cues, mouths[name]))
        total += len(pcm)
        kind = "computer voice" if src is None else "default voice" if src.parent == DEFAULT_DIR else "recorded"
        kinds[kind] = kinds.get(kind, 0) + 1
        print(f"{name}: {length:.1f} s, {src.name if kind == 'recorded' else kind}")
    if total > PARTITION - CODE:
        raise SystemExit(f"the clips are {total / 1e6:.1f} MB, too much for the flash ({(PARTITION - CODE) / 1e6:.1f} MB)")
    # only now that everything worked: a failed run leaves the clips from before as they were
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*.pcm"):
        if old.stem not in lines:
            old.unlink()
    for name, (pcm, _) in made.items():
        (OUT_DIR / f"{name}.pcm").write_bytes(pcm)
    TABLE.write_text(table(clips), encoding="utf-8")
    os.utime(CMAKE)   # the next build looks again at which clips there are
    print(f"{len(clips)} clips ({', '.join(f'{n} {k}' for k, n in kinds.items())}), {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
