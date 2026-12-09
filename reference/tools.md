# The tools

Everything is in `tools/`. Keys go in `tools/.env` (copy `.env.example`). Never paste a key in chat or print it.
Keep media on a big drive: one folder per film, with `lines/`, `music/`, `stills/`, `clips/`, `art/`, `sound/`, `renders/`, `storyboard/`.

Setup: `cd tools && npm install` (puppeteer-core), Google Chrome, ffmpeg, Python 3.
Build the cut-out tools once (macOS, Apple Vision):
`swiftc -O matte.swift -o matte && swiftc -O cutout.swift -o cutout && swiftc -O heads.swift -o heads`

Read [providers.md](providers.md) for provider selection, connected-tool routing and billing.
Run `python3 tools/check_setup.py --speech kokoro --video fal --transport connected`
from the repo root to check selected prerequisites without requests or generation.

## Sound

| Tool | What it does |
|---|---|
| `voice.py <film folder>` | Previews missing takes by default. Add `--yes` to generate with ElevenLabs, local Kokoro, or an OpenAI-compatible server; `--provider` overrides configuration. Produces the same `rough.mp3` and `timing.json`. `--redo 7`, `--redo 1,3`, or `--redo all` regenerates selected takes. SFX uses local files or separately selected ElevenLabs. |
| `music.py <film folder>` | Cuts the song in `lines.json` → `music` into pieces pinned to line numbers (rewind, silence, drop on a downbeat) and writes `mix.mp3` and `music-only.mp3`. |
| `mix.py` | The final App Shells sound mix: every layer (voice, room sound, whips, thuds) placed in seconds. Copy it per film. It mixes in batches of 60 with `-t END`, because one huge mix hangs or cuts off the end. |

The `lines.json` shape is in `examples/lines.json`: a cast (voice id, stability, style, tempo), then lines with `who`, `text` (with acting tags), `gap` (negative means the next line cuts in) and an optional `tag` (the tool name for the screen).

## Pictures

| Tool | What it does |
|---|---|
| `img.py` | OpenRouter image maker (gemini-3-pro-image). One photo per job, with reference photos. It writes a `.json` next to each photo with the prompt, refs and exact cost. `img.py check` shows the key's balance. |
| `video.py <clips>/prompts.json <name>` | Previews without network calls. Choose `--provider fal` or `--provider runway`, then add `--yes` to generate. Writes `<name>.mp4` and a resumable `<name>.json`; use `--resume` after interruption. End/reference support depends on the model. Runway REST billing is separate from app/MCP credits. See `examples/prompts-providers.json` and provider documentation. |
| `record.mjs` | Records a real page with a scripted cursor, at Retina sharpness. It connects to a signed-in Chrome on port 9333; the window must be in front. Use it for the product's real UI. |

## Cut-outs and tracking (free, on the Mac)

| Tool | What it does |
|---|---|
| `matte` | Cuts the people out of every frame of a clip, so type and UI can sit behind them. |
| `cutout` | Cuts one person out of a still. |
| `heads` → `tracks.py` → `sparkle-tracks.py` | Finds heads in each frame, links them into tracks, and places a sparkle over each head (the purple crowd). |

## Render

| Tool | What it does |
|---|---|
| `stage.html` | The film's stage: every scene type is a `build` and a `seek(t)` function, drawn at 1920x1080. App Shells scene types: `film`, `argue`, `stamp`, `slop`, `chat`, `suit`, `search`, `wall`, `vibe`, `stash`, `apps`, `wash`, `salon`, `finale`, plus a reusable `panelClick`. Add new scene types per film. |
| `render.mjs <scenes.json> <out.mp4>` | Renders the stage frame by frame in 3 headless Chromes and encodes at low priority (a full-speed encode once crashed the Mac). Options: `--from`, `--to`, `--fps`, `--workers`, `--audio`. Set `LD_SCRATCH` to a roomy drive. |
| `join.sh <mix.mp3> <out.mp4>` | Joins the rendered parts in order and adds the mix. Edit the part list per film. |

Render each beat as its own part (`renders/part-wash-v16.mp4`), so one change never re-renders the whole film.
Version every cut (`cut-v8` ... `cut-v18`) and keep the old ones until Mel approves.

## Web copy

```bash
ffmpeg -i cut.mp4 -c:v libx264 -profile:v high -pix_fmt yuv420p -preset slow -crf 24 -maxrate 3M -bufsize 6M -c:a aac -b:a 128k -movflags +faststart demo.mp4
```
