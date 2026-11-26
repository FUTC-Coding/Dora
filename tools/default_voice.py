"""Make DORA's default voice, voice/default/<id>.flac, with Kokoro (an open text-to-speech model, Apache 2.0).

You only need this if you change voice/lines.tsv for everyone, e.g. in a fork. For your own DORA, record the
lines instead, or let make_clips.py use your computer's voice for changed lines (see voice/README.md).

    pip install kokoro-onnx soundfile        (in a virtual environment)
    download kokoro-v1.0.onnx and voices-v1.0.bin from github.com/thewh1teagle/kokoro-onnx/releases
    python tools/default_voice.py <folder with those two files>
    python tools/make_clips.py --default     then build and flash
"""

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOICE, SPEED = "af_heart", 1.1


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    import soundfile
    from kokoro_onnx import Kokoro

    model = Path(sys.argv[1])
    kokoro = Kokoro(str(model / "kokoro-v1.0.onnx"), str(model / "voices-v1.0.bin"))
    with (ROOT / "voice" / "lines.tsv").open(encoding="utf-8", newline="") as f:
        lines = {r["id"]: r["line"] for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
    out = ROOT / "voice" / "default"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.flac"):
        if old.stem not in lines:
            old.unlink()
    for name, text in lines.items():
        # shouting is written in capitals: read those as words, not letter by letter
        spoken = re.sub(r"\b[A-Z]{2,}\b", lambda m: m.group(0).lower(), text)
        audio, rate = kokoro.create(spoken, voice=VOICE, speed=SPEED, lang="en-us")
        soundfile.write(out / f"{name}.flac", audio, rate)
        print(name)
    with (out / "texts.tsv").open("w", encoding="utf-8", newline="") as f:
        f.write("id\tline\n" + "".join(f"{n}\t{t}\n" for n, t in lines.items()))
    print(f"{len(lines)} lines in {out}")


if __name__ == "__main__":
    main()
