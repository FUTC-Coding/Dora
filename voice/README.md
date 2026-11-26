# DORA's voice

`lines.tsv` has everything she says. Out of the box a text-to-speech model says it (Kokoro, in `default/`; ready to
flash in `firmware/main/default/`). A real voice is a lot funnier, and it can shout: record the lines yourself, or ask
someone.

1. Install [ffmpeg](https://ffmpeg.org/download.html).
2. Record each line (shout where it's in capitals) and save it in `voice/clips/` under its id: `yell1.wav`,
   `boot.mp3`... WAV, MP3, M4A, FLAC and OGG work, at any quality. Silence at the ends is cut off and the volume is
   evened out for you. Lines without a recording keep the default voice.
3. Run `python tools/make_clips.py` and flash the firmware again.

Recordings in `voice/clips/` are ignored by git, and so is what `make_clips.py` makes of them, so you can't publish
someone's voice by accident. To go back to the default voice, delete `firmware/main/clips.c` and flash again.

For mouth shapes that match the words, put [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync/releases)
in your `PATH` or unpack it into `tools/rhubarb/`, and run `make_clips.py` again. Without it her mouth follows the
loudness.

## Change the lines

Edit the text in `lines.tsv` (the columns are separated by tabs) and run `make_clips.py`. A changed line that you
haven't recorded is spoken by your computer's voice (built into Windows and macOS; on Linux install espeak-ng). To make
the default voice say it, see `tools/default_voice.py`. The id says when a line is used:

| Ids | When |
|---|---|
| `boot` | she starts up |
| `open`, `open3`, `happy3`, `annoyed1` | you open Instagram |
| `tiktok`, `open2`, `open` | you open TikTok |
| `reopen1`, `reopen2` | you open it again 1 to 2 minutes after your last scrolling (she notices that you stopped after 1) |
| `reopen2` | you open it again within 5 minutes |
| `morning`, `latenight` | Instagram before 10, anything between 0 and 5 o'clock |
| `annoyed2` to `annoyed7`, `open` | now and then while she is annoyed (`annoyed5` and `annoyed6`: only for Instagram) |
| `angry5`, `angry6`, `threat1`, `rant3`, `rant7`, `rant8` | now and then while she is angry |
| `yell...` | the moment she turns furious, and now and then after that (with `rant5`) |
| `longscroll` | after 30 minutes without a break |
| `stopped1` to `stopped4` | you put the phone away (`stopped2`: only if she was angry) |

To add or remove lines, change `lines.tsv` and the lists at the top of [`server/anger.py`](../server/anger.py). Leave at
least one line in each list, and keep `boot`, `morning`, `latenight`, `longscroll`, `reopen1` and `reopen2`: the code
asks for those by name. Any id that starts with `yell` can be yelled when she turns furious.

## What her face does

`cues.tsv` has, for each line, the mood she says it in and what her face does at which word. For example
`sigh@start; furious@HATE; steam@HERE`: she sighs, turns furious at "hate" and steams at "here". The expressions and the
exact rules are at the top of [`tools/make_clips.py`](../tools/make_clips.py).
