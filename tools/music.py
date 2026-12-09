#!/usr/bin/env python3
"""Cut a music track into pieces, lay them under the voice track, and duck the music under the voices.

    python3 music.py "<project folder>"

Reads lines.json "music":
  {"file": "music/track.mp3", "gain_db": -14, "end": 72.0,
   "pieces": [{"at": 0.0, "from": 0.0, "to": 5.2, "fade_out": 0.05},
              {"at": 5.2, "from": 4.0, "to": 5.2, "reverse": true, "speed": 2.0, "fade_out": 0.3},
              {"at": 10.5, "from": 0.813, "to": 49.4, "fade_in": 0.02}]}
"at" = where the piece starts in the video, "from"/"to" = the part of the song.
Needs rough.mp3 from voice.py. Writes mix.mp3 (voices + music) and music-only.mp3.
"""
import json, subprocess, sys
from pathlib import Path


def main():
    folder = Path(sys.argv[1])
    spec = json.loads((folder / "lines.json").read_text())["music"]
    song, gain, end = folder / spec["file"], spec.get("gain_db", -14), spec["end"]

    # Pieces can be pinned to lines instead of seconds, so they follow the voices when a line changes length:
    #   "at_line": 7, "at_offset": -0.1   -> starts 0.1 s before line 7 starts
    #   "until_line": 24, "until_offset": 0 -> the song piece is cut so it ends where line 24 starts
    #   "until_line_end": 19               -> ... or where line 19 ends
    starts = {x["n"]: x for x in json.loads((folder / "timing.json").read_text())["lines"]}
    resolved = []
    for p in spec["pieces"]:
        p = dict(p)
        if "at_line" in p:
            p["at"] = starts[p["at_line"]]["start"] + p.get("at_offset", 0)
        stop = None
        if "until_line" in p:
            stop = starts[p["until_line"]]["start"] + p.get("until_offset", 0)
        if "until_line_end" in p:
            stop = starts[p["until_line_end"]]["end"] + p.get("until_offset", 0)
        if stop is not None:
            p["to"] = min(p.get("to", 1e9), p["from"] + (stop - p["at"]) * p.get("speed", 1.0))
        resolved.append(p)
    if "end_after_line" in spec:
        end = starts[spec["end_after_line"]]["end"] + spec.get("end_pad", 2.0)

    parts, labels = [], []
    for k, p in enumerate(resolved):
        chain = [f"atrim={p['from']}:{p['to']}", "asetpts=PTS-STARTPTS"]
        if p.get("reverse"):
            chain.append("areverse")
        if p.get("speed"):
            chain.append(f"atempo={p['speed']}")
        dur = (p["to"] - p["from"]) / p.get("speed", 1.0)
        if p.get("fade_in"):
            chain.append(f"afade=t=in:d={p['fade_in']}")
        if p.get("fade_out"):
            chain.append(f"afade=t=out:st={max(0, dur - p['fade_out'])}:d={p['fade_out']}")
        ms = int(p["at"] * 1000)
        chain.append(f"adelay={ms}|{ms}")
        parts.append(f"[0:a]{','.join(chain)}[m{k}]")
        labels.append(f"[m{k}]")
    n = len(labels)
    bus = (f"{''.join(labels)}amix=inputs={n}:normalize=0,volume={gain}dB,apad,atrim=0:{end},"
           f"afade=t=out:st={end - 1.5}:d=1.5[music]")
    music_only = folder / "music-only.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(song), "-filter_complex", ";".join(parts + [bus]),
                    "-map", "[music]", "-b:a", "192k", str(music_only)], check=True)

    # Voices on top of the music. "duck": true pumps the music down under every line (Mel 12-03 found that
    # weird with lines this close together), so the default is a steady music level. "voice_db" lifts the voices.
    vdb = spec.get("voice_db", 0)
    if spec.get("duck"):
        duck = ("[1:a]apad,atrim=0:{e},volume={v}dB,asplit=2[v1][v2];"
                "[0:a][v1]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[ducked];"
                "[ducked][v2]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]").format(e=end, v=vdb)
    else:
        duck = ("[1:a]apad,atrim=0:{e},volume={v}dB[v];"
                "[0:a][v]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]").format(e=end, v=vdb)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(music_only), "-i", str(folder / "rough.mp3"),
                    "-filter_complex", duck, "-map", "[out]", "-b:a", "192k", str(folder / "mix.mp3")], check=True)
    print(f"mix.mp3: {end:.1f} s, {n} music pieces")


if __name__ == "__main__":
    main()
