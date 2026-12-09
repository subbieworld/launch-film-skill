# launch-film

**A Codex and Claude Code skill for making a product launch film:** real-looking film shots, your real app UI acting on them, voices, music and sound.
It's the process behind the [App Shells](https://appshells.com) launch film (75 s, 16:9). Press "Watch demo" there to see the whole thing.

![The first six seconds of the App Shells launch film](docs/hook.gif)

It cost about **$22** in AI photos and clips, and took 6 days and 18 cuts.
This repo is everything we learned, written as a shared skill so Codex or Claude Code can make the next one with you. The original App Shells examples remain included.

---

## Set up

### 1. Install for your agent

```bash
mkdir -p ~/Developer
git clone https://github.com/subbieworld/launch-film-skill.git ~/Developer/launch-film-skill
cd ~/Developer/launch-film-skill
```

For **Codex**:

```bash
mkdir -p ~/.codex/skills
ln -s ~/Developer/launch-film-skill ~/.codex/skills/launch-film
```

For **Claude Code**:

```bash
mkdir -p ~/.claude/skills
ln -s ~/Developer/launch-film-skill ~/.claude/skills/launch-film
```

Use one checkout for both agents. Do not overwrite an existing skill link. Codex
metadata lives in `agents/openai.yaml`; `SKILL.md`, references and tools are shared.
In Codex, invoke `$launch-film`; in Claude Code, ask for a launch film or use the
installed skill. Start a new session if your client does not discover it immediately.

### 2. Choose providers

| Work | Choices | Access |
|---|---|---|
| Speech | ElevenLabs, local Kokoro, other OpenAI-compatible speech server | API key for hosted services; local Kokoro normally needs none |
| Video | fal.ai or Runway | Connected tools when available, or explicit API credentials |
| Photos | Existing OpenRouter helper, or your selected image tool | Only the selected service needs credentials |
| Sound effects | Local audio files or ElevenLabs | Configured separately from speech |

Read **[provider setup and examples](reference/providers.md)** for JSON settings,
commands, supported model limits and local Kokoro setup. Installing the skill does
not start services, generate media, or purchase credits. Connecting fal/Runway to
ChatGPT does not provide a Python API key; the skill discovers connected tools
and uses them where sufficient.

**Runway billing matters:** connected tools use your Runway account credits.
`tools/video.py --provider runway` uses the **separate Runway developer API** and
`RUNWAYML_API_SECRET`. Do not use it expecting to spend subscription credits.

### 3. Install only the tools you need

Run the following commands from the repository root (`~/Developer/launch-film-skill`).
For the Python media helpers, use Python 3.10+ and ffmpeg (which includes ffprobe):

```bash
brew install ffmpeg python
```

Check `python3 --version`. If your shell still selects Apple's older Python, use
your installed `python3.11` (or another 3.10+ interpreter) in the commands below.
No Python packages or virtual environment are required for the provider helpers.

For local page recording and the bundled HTML renderer, also install Node and
Google Chrome, then install the renderer dependencies:

```bash
brew install node
npm --prefix tools install
```

For script API credentials, copy the template once without replacing existing keys:

```bash
cp -n tools/.env.example tools/.env
```

Add only selected provider keys to `tools/.env`, or use environment variables.
Never paste keys into chat. `.env` is ignored by Git.

```dotenv
FAL_KEY=
ELEVENLABS_API_KEY=
RUNWAYML_API_SECRET=
OPENROUTER_IMAGE_KEY=
KOKORO_BASE_URL=http://localhost:8880/v1
KOKORO_API_KEY=
TTS_BASE_URL=
TTS_API_KEY=
```

The optional cut-out helpers use Apple Vision and require macOS. Build them only
if the film needs cut-outs, from `tools/`:

```bash
swiftc -O matte.swift -o matte
swiftc -O cutout.swift -o cutout
swiftc -O heads.swift -o heads
```

### 4. Check setup and preview a first project

For local Kokoro speech and connected fal video:

```bash
python3 tools/check_setup.py --speech kokoro --video fal --transport connected
```

The check does not contact services or spend credits. For script-based video use
`--transport api`; it checks that the selected key is configured without printing
it. It does not verify account access, model availability or that Kokoro is running.

Create a separate film folder and copy the starter configuration:

```bash
mkdir -p ~/Movies/launch-film-demo/clips ~/Movies/launch-film-demo/stills
cp -n examples/lines-kokoro.json ~/Movies/launch-film-demo/lines.json
cp -n examples/prompts-providers.json ~/Movies/launch-film-demo/clips/prompts.json
python3 tools/voice.py ~/Movies/launch-film-demo
python3 tools/video.py ~/Movies/launch-film-demo/clips/prompts.json approach-v1
```

These previews work without credentials or a running speech server. Before actual
video generation, put your approved frame at `stills/approach.png` in that film
folder. Before speech generation, start Kokoro as described in the provider guide.
The starter voice is configured for Kokoro; add a provider-specific cast voice
before switching to ElevenLabs or another speech engine.

For an existing film, select its configured providers:

```bash
# Voice provider is configured in the film's lines.json:
python3 tools/voice.py /path/to/film --provider kokoro
# Compare routes using examples/prompts-providers.json as a starting point:
python3 tools/video.py /path/to/film/clips/prompts.json approach-v1 --provider fal
python3 tools/video.py /path/to/film/clips/prompts.json approach-v1 --provider runway
```

These commands preview without generation or output writes, including when all takes are already cached. Add `--yes` only when ready to execute
the selected takes (or rebuild a cached voice mix). Required local tools and keys are checked before submission. Video jobs save their IDs immediately; use `--resume` after an
interrupted wait/download instead of paying for the same clip again. Voice files
retain the original `rough.mp3`/`timing.json` editing workflow across providers.

### 5. Ask your agent

> Use $launch-film to make a launch film for my app. Here is the website and a
> reference I like. Use local Kokoro for voice and my connected fal account for
> motion; show the expected generation cost first.

The skill preserves your approved creative direction and budget. The App Shells
recipe below is a worked example, not a requirement that every film use the same
voices, pacing, UI style or soundtrack.

### Check the adapters without paid calls

```bash
python3 -m unittest discover -s tests -v
```

Remote calls are mocked; the audio integration test uses ffmpeg/ffprobe locally.
Live provider quality and account access must be checked separately.

---

## How a film gets made

### 1. Script first, before any pictures

Real people say the problem in their own words, then each tool answers in two or three words. The ending replays the opening, and now it works.

![Three people ask their AI for an app at the same time](docs/hook.jpg)

> "Chat... let's build an app!" / "No, a dating app!" / "No, a budget app!" *(DJ rewind)* "Why does it always look so bad?"

### 2. Voices, then music

In the original film, three characters and a narrator came from ElevenLabs, acted with tags like `[excited]` and `[flat, tired]`. Then you pick the song, because it sets the pace. Every picture is timed to the finished sound.

### 3. Photos of every scene first

Each beat is planned as finished-looking frames, with the real UI already placed in them. You pick the ones you want before anything moves.

![Stills for the Dissector beat: jealous in the laundromat, the washer records, screens on the line, the map](docs/stills-first.jpg)

### 4. Photo → clip → finished shot

A photoreal still, then a 3 to 4 second Kling clip with the camera locked and lips closed (nobody ever talks on camera), then type, UI and sound on top.

![The same shot as a photo, as a clip, and finished in the film](docs/recipe.jpg)

### 5. One strange moment per beat

Hundreds of people in the same purple suit with an AI sparkle over every head. Then the answer, on a quiet cream background.

![The purple crowd, and the line that answers it](docs/crowd.jpg)

### 6. The app's real UI changes the scene

A search bar shows no results and she's sad. Then "Right here", and the wall fills while her hair turns copper. UI never just floats around.

![Search shows no results, then the wall fills and she's happy](docs/ui.jpg)

### 7. Each tool becomes a thing in that person's world

The Dissector is a washing machine that screen-records the app, with the screens hung on a clothesline. The Idea Checker is a salon mirror that counts down 60 seconds. Competitor Analysis is gossip under the hood dryers.

![The washer, the clothesline, the mirror countdown and the hood-dryer gossip](docs/tools.jpg)

### 8. The ending pays off the hook

The same three people ask again, and now it works: "...oh."

![Her kitchen bursts into flowers, he brings a bouquet, the logo](docs/ending.jpg)

### 9. Pace and ship

Every cut pushes forward into the next shot, and there's no silence. Export a 25 MB web copy and put it on your site. No video host needed.

---

## What's inside

| | |
|---|---|
| [`SKILL.md`](SKILL.md) | Shared Codex/Claude production workflow and provider routing |
| [`agents/openai.yaml`](agents/openai.yaml) | Codex display metadata and invocation prompt |
| [`reference/providers.md`](reference/providers.md) | Speech/video provider configuration, billing routes and resume behavior |
| [`reference/original-workflow.md`](reference/original-workflow.md) | Original App Shells workflow and Mel’s creative notes |
| [`reference/app-shells-film.md`](reference/app-shells-film.md) | The App Shells film beat by beat, with what got rejected and what landed |
| [`reference/prompts.md`](reference/prompts.md) | The photo, fix-edit and clip prompt shapes that worked |
| [`reference/tools.md`](reference/tools.md) | How to run each tool |
| [`tools/`](tools) | Voices, music cutting, photos, clips, page recording, cut-outs, the HTML stage, the frame-by-frame renderer and the sound mix |
| [`examples/`](examples) | The approved script, the voice lines, clip prompts, a photo record and one scene file |

## What the App Shells film cost

| | How many | Cost |
|---|---|---|
| Photos (OpenRouter) | 41 | about $5.70 |
| Clips (fal.ai, Kling 4.0) | 21 | $16.21 |
| Voices and sound (ElevenLabs) | 50 takes | about 2,400 credits |
| Cut-outs, 3D, renders | | free |

Made by [Subbie World](https://github.com/subbieworld). MIT license.
