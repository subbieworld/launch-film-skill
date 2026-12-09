#!/usr/bin/env python3
"""Voice a launch demo with selectable providers, then lay the lines into one rough track.

    python3 voice.py "<project folder>"            # preview missing takes; add --yes to generate
    python3 voice.py "<project folder>" --redo 7 --yes  # voice line 7 again, then rebuild
    python3 voice.py "<project folder>" --provider kokoro --redo all --yes

The project folder holds lines.json:
  {"cast": {"A": {"voice": "<id>", "stability": 0.35, "style": 0.4}, ...},
   "lines": [{"who": "A", "text": "[excited] Chat... let's build an app!", "gap": -0.15, "tag": "INSPIRATION"},
             {"who": "SFX", "text": "DJ vinyl rewind scratch", "seconds": 1.2}, ...]}
"gap" is the pause after the line before the next one starts (negative = the next one cuts in).
Output: lines/NN-who.mp3, rough.mp3, timing.json (start and end of every line, for the picture renderer).
The ElevenLabs key is ELEVENLABS_API_KEY in tools/.env (or the environment). Never paste it in chat.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from provider_common import fingerprint, require_binaries, safe_name, write_json
from speech_providers import PROVIDERS, preflight, sound_plan, speech_config, speech_plan, synthesize

DEFAULT_GAP = 0.3


def duration(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]).decode())


def main():
    parser = argparse.ArgumentParser(description="Voice lines using ElevenLabs, local Kokoro, or an OpenAI-compatible server.")
    parser.add_argument('folder', type=Path)
    parser.add_argument('--provider', choices=PROVIDERS)
    parser.add_argument('--redo', default='', help='Comma-separated 1-based line numbers, or all')
    parser.add_argument('--yes', action='store_true', help='Generate the previewed missing/selected takes')
    parser.add_argument('--dry-run', action='store_true', help='Preview only; no network or output writes')
    args = parser.parse_args()
    folder = args.folder
    spec = json.loads((folder / 'lines.json').read_text())
    cast, lines = spec['cast'], spec['lines']
    if not lines:
        raise ValueError('lines.json needs at least one line.')
    redo = set(range(1, len(lines) + 1)) if args.redo == 'all' else {int(x) for x in args.redo.split(',') if x}
    if not redo.issubset(range(1, len(lines) + 1)):
        raise ValueError('--redo contains an out-of-range line number.')
    config = speech_config(spec, args.provider)
    plans, files = [], []
    # Preflight the entire script so an unsupported SFX line cannot fail after paid takes.
    for i, ln in enumerate(lines, 1):
        who = safe_name(ln['who'])
        out = folder / 'lines' / f'{i:02d}-{who}.mp3'
        plan = sound_plan(ln, spec, config, folder) if who == 'SFX' else speech_plan(ln, cast[who], config)
        stamp = fingerprint(plan)
        side = out.with_suffix('.json')
        if out.exists() and i not in redo:
            if side.exists():
                if json.loads(side.read_text()).get('fingerprint') != stamp:
                    raise ValueError(f'{out.name} has different text/provider/settings. Use --redo {i} or --redo all after reviewing.')
            elif config['provider'] != 'elevenlabs':
                raise ValueError(f'{out.name} has no provenance. Use --redo {i} before switching providers.')
        plans.append((plan, stamp, out, not out.exists() or i in redo))
        files.append(out)
    pending = [p for p in plans if p[3]]
    print(f"Speech provider: {config['provider']}; {len(pending)} takes to make, {len(lines) - len(pending)} reused.")
    for plan, _, out, needed in plans:
        if needed:
            print(f"  {out.name}: {plan['provider']}")
    print('Local Kokoro has no hosted inference charge; remote service pricing depends on model/account. SFX may use a separate provider.')
    if args.dry_run or not args.yes:
        print('Preview only. Use --yes for the selected takes; no requests sent.')
        return
    require_binaries('ffmpeg', 'ffprobe')
    preflight([plan for plan, _, _, needed in plans if needed])
    (folder / 'lines').mkdir(exist_ok=True)
    for plan, stamp, out, needed in plans:
        if not needed:
            continue
        temp = out.with_name(out.stem + '.pending.mp3')
        if plan['provider'] == 'file':
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', plan['file'], '-b:a', '192k', str(temp)], check=True, timeout=600)
        else:
            temp.write_bytes(synthesize(plan, config))
        if duration(temp) <= 0:
            raise ValueError(f'Provider returned empty audio for {out.name}.')
        temp.replace(out)
        write_json(out.with_suffix('.json'), {'fingerprint': stamp, **plan})
        print(f'voiced {out.name}')

    # Tighten: trim silence around each line, and speed up a voice by its cast "tempo"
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
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(f), "-af", chain, "-b:a", "192k", str(out)], check=True, timeout=600)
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

    args, mix = ["ffmpeg", "-nostdin", "-v", "error", "-y"], []
    for k, x in enumerate(timing):
        args += ["-i", str(folder / x["file"])]
        ms = int(x["start"] * 1000)
        mix.append(f"[{k}:a]adelay={ms}|{ms}[a{k}]")
    labels = "".join(f"[a{k}]" for k in range(len(timing)))
    # Bound padding at the filter itself: an infinite apad can stall FFmpeg at EOF.
    mix.append(f"{labels}amix=inputs={len(timing)}:normalize=0:duration=longest,apad=whole_dur={total},atrim=duration={total}[out]")
    subprocess.run(args + ["-filter_complex", ";".join(mix), "-map", "[out]", "-t", str(total), "-b:a", "192k",
                           str(folder / "rough.mp3")], check=True, timeout=600)
    print(f"rough.mp3: {total:.1f} s, {len(timing)} lines")


if __name__ == "__main__":
    try:
        main()
    except subprocess.TimeoutExpired:
        sys.exit("Local audio processing timed out. Generated takes are retained; rerun with --yes to rebuild from cache.")
    except subprocess.CalledProcessError:
        sys.exit("Audio processing failed. Check source files and ffmpeg output; completed takes are retained.")
    except (ValueError, RuntimeError, KeyError, OSError) as error:
        sys.exit(str(error))
