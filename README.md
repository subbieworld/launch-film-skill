# launch-film

**A Claude skill for making a product launch film:** real-looking film shots, your real app UI acting on them, voices, music and sound.
It's the process behind the [App Shells](https://appshells.com) launch film (75 s, 16:9). Press "Watch demo" there to see the whole thing.

![The first six seconds of the App Shells launch film](docs/hook.gif)

It cost about **$22** in AI photos and clips, and took 6 days and 18 cuts.
This repo is everything we learned, written as a skill so Claude can make the next one with you, one step at a time.

---

## Set up

### Step 1. Make three accounts and get a key from each

| Service | What it makes | Where the key is | Cost |
|---|---|---|---|
| [ElevenLabs](https://elevenlabs.io) | The voices and sound effects | Settings → API keys | A Starter plan is enough. The whole film used about 2,400 credits. |
| [fal.ai](https://fal.ai) | The video clips (Kling 4.0) | Dashboard → Keys. Add $10 to $20 of credit under Billing. | $0.235 a second, so a 4 s clip is $0.94 |
| [OpenRouter](https://openrouter.ai) | The photos (Gemini 3 Pro Image) | Settings → Keys. Set a credit limit on the key. | About $0.14 a photo |

### Step 2. Get the tools on your Mac

You need [Claude Code](https://claude.com/claude-code), Google Chrome, and these from [Homebrew](https://brew.sh):

```bash
brew install ffmpeg node python
```

### Step 3. Install the skill

```bash
git clone https://github.com/subbieworld/launch-film-skill.git ~/Developer/launch-film-skill
ln -s ~/Developer/launch-film-skill ~/.claude/skills/launch-film
cd ~/Developer/launch-film-skill/tools
npm install
cp .env.example .env
```

### Step 4. Add your keys

Open `tools/.env` in a text editor and paste your three keys after the `=` signs. Never paste a key into a chat.

```
FAL_KEY=
ELEVENLABS_API_KEY=
OPENROUTER_IMAGE_KEY=
```

`.env` is in `.gitignore`, so your keys never get committed.

### Step 5. Build the free cut-out tools (once)

These cut people out of each frame so text and UI can sit behind them. They use Apple Vision on your Mac. Run this in the `tools` folder:

```bash
swiftc -O matte.swift -o matte && swiftc -O cutout.swift -o cutout && swiftc -O heads.swift -o heads
```

### Step 6. Ask Claude

Open Claude Code and say something like:

> Make a launch film for my app. Here's my website and a launch video I love: …

Claude loads the skill and walks you through the steps below. It shows you the cost before anything is paid for and waits for your yes at every step.

---

## How a film gets made

### 1. Script first, before any pictures

Real people say the problem in their own words, then each tool answers in two or three words. The ending replays the opening, and now it works.

![Three people ask their AI for an app at the same time](docs/hook.jpg)

> "Chat... let's build an app!" / "No, a dating app!" / "No, a budget app!" *(DJ rewind)* "Why does it always look so bad?"

### 2. Voices, then music

Three characters and a narrator from ElevenLabs, acted with tags like `[excited]` and `[flat, tired]`. Then you pick the song, because it sets the pace. Every picture is timed to the finished sound.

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
| [`SKILL.md`](SKILL.md) | The process step by step: what to approve, the look, the costs, how to read feedback, and the checks before showing a cut |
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
