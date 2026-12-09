#!/usr/bin/env python3
"""Voice a launch demo script line by line with ElevenLabs, then lay the lines out into one rough track.

    python3 voice.py "<project folder>"            # voices missing lines, makes SFX, builds rough.mp3
    python3 voice.py "<project folder>" --redo 7   # voice line 7 again (1-based), then rebuild

The project folder holds lines.json:
  {"cast": {"A": {"voice": "<id>", "stability": 0.35, "style": 0.4}, ...},
   "lines": [{"who": "A", "text": "[excited] Chat... let's build an app!", "gap": -0.15, "tag": "INSPIRATION"},
             {"who": "SFX", "text": "DJ vinyl rewind scratch", "seconds": 1.2}, ...]}
"gap" is the pause after the line before the next one starts (negative = the next one cuts in).
Output: lines/NN-who.mp3, rough.mp3, timing.json (start and end of every line, for the picture renderer).
The ElevenLabs key is ELEVENLABS_API_KEY in tools/.env (or the environment). Never paste it in chat.
"""
import json, os, subprocess, sys, urllib.request, urllib.error
from pathlib import Path

KEYS = Path(__file__).resolve().parent / ".env"
MODEL = "eleven_v4"
DEFAULT_GAP = 0.3


def key():
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"]
    for line in KEYS.read_text().splitlines():
        if line.startswith("ELEVENLABS_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"')
    sys.exit("No ElevenLabs key")


def post(path, body, out):
    r = urllib.request.Request("https://api.elevenlabs.io/v1" + path, data=json.dumps(body).encode(),
                               headers={"xi-api-key": key(), "Content-Type": "application/json"})
    try:
        out.write_bytes(urllib.request.urlopen(r, timeout=120).read())
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs {e.code}: {e.read()[:300]!r}")


def duration(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]).decode())


def main():
    folder = Path(sys.argv[1])
    redo = {int(x) for x in sys.argv[sys.argv.index("--redo") + 1].split(",")} if "--redo" in sys.argv else set()
    spec = json.loads((folder / "lines.json").read_text())
    cast, lines = spec["cast"], spec["lines"]
    (folder / "lines").mkdir(exist_ok=True)

    files = []
    for i, ln in enumerate(lines, 1):
        out = folder / "lines" / f"{i:02d}-{ln['who']}.mp3"
        if not out.exists() or i in redo:
            if ln["who"] == "SFX":
                post("/sound-generation", {"text": ln["text"], "duration_seconds": ln.get("seconds", 1.5),
                                           "prompt_influence": 0.6}, out)
            else:
                c = cast[ln["who"]]
                post(f"/text-to-speech/{c['voice']}?output_format=mp3_44100_128",
                     {"text": ln["text"], "model_id": c.get("model", MODEL),
                      "voice_settings": {"stability": c.get("stability", 0.45), "similarity_boost": 0.85,
                                         "style": c.get("style", 0.2), "use_speaker_boost": True}}, out)
            print(f"voiced {out.name}")
        files.append(out)

    # Tighten: trim the silence ElevenLabs leaves around each line, and speed up a voice by its cast "tempo"
    # (pitch kept). The voiced takes stay untouched in lines/; the tightened copies go in lines/tight/.
    (folder / "lines" / "tight").mkdir(exist_ok=True)
    trim = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
    tight = []
    for ln, f in zip(lines, files):
        out = folder / "lines" / "tight" / f.name
        tempo = 1.0 if ln["who"] == "SFX" else cast[ln["who"]].get("tempo", 1.0)
        chain = trim if ln["who"] != "SFX" else "anull"
        if tempo != 1.0:
            chain += f",atempo={tempo}"
        if ln.get("volume_db"):
            chain += f",volume={ln['volume_db']}dB"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-af", chain, "-b:a", "192k", str(out)], check=True)
        tight.append(out)
    files = tight
    gap_scale = spec.get("gap_scale", 1.0)

    # Lay the lines end to end; each line's gap says how long until the next one starts.
    t, timing = 0.5, []
    for i, (ln, f) in enumerate(zip(lines, files), 1):
        d = duration(f)
        timing.append({"n": i, "who": ln["who"], "text": ln["text"], "tag": ln.get("tag"),
                       "start": round(t, 2), "end": round(t + d, 2), "file": f"lines/tight/{f.name}"})
        gap = ln.get("gap", DEFAULT_GAP)
        t = max(0.0, t + d + (gap * gap_scale if gap > 0 else gap))
    total = max(x["end"] for x in timing) + 1.0
    (folder / "timing.json").write_text(json.dumps({"seconds": round(total, 2), "lines": timing}, indent=1))

    args, mix = ["ffmpeg", "-v", "error", "-y"], []
    for k, x in enumerate(timing):
        args += ["-i", str(folder / x["file"])]
        ms = int(x["start"] * 1000)
        mix.append(f"[{k}:a]adelay={ms}|{ms}[a{k}]")
    labels = "".join(f"[a{k}]" for k in range(len(timing)))
    mix.append(f"{labels}amix=inputs={len(timing)}:normalize=0,apad,atrim=0:{total}[out]")
    subprocess.run(args + ["-filter_complex", ";".join(mix), "-map", "[out]", "-t", str(total), "-b:a", "192k",
                           str(folder / "rough.mp3")], check=True)
    print(f"rough.mp3: {total:.1f} s, {len(timing)} lines")


if __name__ == "__main__":
    main()
