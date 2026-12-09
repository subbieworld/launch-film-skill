---
name: launch-film
description: How Mel makes a launch film for a product (the App Shells "Watch demo" film people loved, Dec 2026). Use whenever Mel asks for a launch video, demo film, product film, website hero video, "like the App Shells video", or a new film for Shorties, Anti Social or any app. Covers the order of work (reference, script, voices, music, stills, clips, motion, sound, ship), what Mel approves at each step, the look, the costs and the tools in this repo.
---

# Launch film

This is the process behind the App Shells launch film (75 s, 16:9, live on appshells.com as "Watch demo").
Mel's verdict: "Yes I love this. I don't cut it. I love it."
It took 6 days, 75 messages from Mel, 18 cuts, and about $22 of AI pictures and clips.

The film works because of five choices. Keep all five:

1. **Real people in real places say the customer's problem in their own words.** No feature list.
2. **Each tool becomes a thing in that person's world.** The Dissector is a washing machine that takes the app apart. The Idea Checker is a salon mirror.
3. **The real app's UI acts on the film shot.** A cursor, a search bar or a side panel click changes the scene. UI never just floats around.
4. **The camera never stops moving forward.** Every cut is a push-in, and there's no silence.
5. **Stills first, then motion.** Mel picks every frame before anything gets animated.

Read `reference/app-shells-film.md` for the whole film beat by beat, with what Mel said at each step.
Read `reference/prompts.md` before writing any picture or clip prompt.
Read `reference/tools.md` before running anything in `tools/`.

## The order of work

Never skip ahead. Each step ends with Mel's yes. Ask her one short question at a time.

### 1. Reference: take it apart, don't copy it

- Ask which product, where the film will live (site hero, App Store, social) and the frame (16:9 for a site).
- Look at the launch films Mel sends (posts.design, refs.video, Shotbase). Pull out *how* they were made: order, pacing, how words and pictures land together, what moves.
- Write our own film. Never propose a side-by-side clone.
- Read the product's live site first: the hero line, the menu, the real tool names. Mel's first rejection was a script about one tool while the site had moved on.
- Expect more references along the way. Whenever a beat felt flat, Mel brought a new film. Study each one before answering.

### 2. Script first, before any pictures

The formula that landed on draft 6 (drafts 1 to 5 were flat feature lists and got "i hate your script"):

- **Hook, 3 voices interrupting each other**, asking their AI for an app: "Chat... let's build an app!" / "No, a dating app!" / "No, a budget app!" Then a DJ rewind scratch, then two tired lines: "Why does it always look so bad?" / "Why do I get no downloads?"
- **The turn:** the narrator names the real reason in one line ("Because AI doesn't know your taste."), then the product in one line.
- **One beat per tool, in the order of the product's real menu.** A character asks in their own words ("How did they make that app so good?"). The narrator answers in two or three words ("Dissect it."), then one line of what it does. The tool's name lands on screen.
- **The ending replays the opening ask, and now it works:** "Chat. Let's build an app." / "...oh." / "Okay. Now the dating app." / "And the budget app!"
- **Close on the name and the slogan.** "App Shells. Build with taste."
- Mel writes the hook herself and edits single lines. Take her wording exactly ("Your saves become a style guide.", not "rules").
- Leave out anything that's still "coming soon", unless Mel says otherwise.
- Fifth-grade words, short lines, no commas in on-screen text.

### 3. Voices

- Cast 3 characters plus a narrator from ElevenLabs. Send 2 or 3 samples per part and let Mel pick (she picked by ear, and changed her mind once she'd heard them).
- Act the lines with tags: `[excited]`, `[interrupting]`, `[flat, tired]`, `[amazed, quiet]`. Plain reads got rejected.
- Run every take through speech-to-text. eleven_v4 sometimes changes words ("Chat" came out as "Chad").
- `tools/voice.py` voices `lines.json`, builds `rough.mp3` and `timing.json`. Redo single lines with `--redo 7`.
- When a stretch of the film is silent, add a line. Mel: "there's an empty silence". Every stretch needs a voice.

### 4. Music sets the pace

- Mel picks the song ("music helps with determining the pace"). Ask for it before any pictures.
- Cut the song to the lines with `tools/music.py`: it rewinds on the scratch, goes silent on the sad lines, and drops back in on a downbeat at the turn.
- Keep the music steady under the voices. Ducking sounded "weird" with lines this close together. Music at about -9 dB, voices at +3 dB.
- Sound effects sit under the voices. The first DJ scratch was too loud.
- Once Mel says the mix sounds good, the timing is locked. Every picture is timed to `timing.json` from then on.

### 5. The look: real film, made from stills

What got rejected, in order: black-and-white photos, posed people talking at the camera, cartoon or painted people ("too cartoony... i prefer like realism but good realism"), and a person standing in a street saying a line they'd say at home.

What works:

- **Photoreal 35 mm film.** Warm, dim, golden, grainy. Real skin with pores. Messy, lived-in places where nothing matches (different cars, different shops, clutter).
- **Each person sits where they'd really say the line:** a kitchen at night with a laptop, a laundromat on a phone, a salon chair.
- **Nobody ever talks on camera.** Lips stay closed. The voices come only from the soundtrack. "ai gets the lip syncing bad".
- **Recurring characters.** The grandma in the laundromat comes back in the salon and becomes Pearl, the teacher. A good still that didn't fit gets used later ("i dont wanna waste that one").
- **One surreal moment per beat:** a street full of people in the same purple suit with an AI sparkle over every head; a kitchen that bursts into flowers.

The recipe for every shot:
**still (gemini-3-pro-image, $0.14) → a fix edit if needed → Mel's OK → Kling 4.0 image-to-video, 3 or 4 s, locked camera, lips closed ($0.70 to $0.94) → cut people out with `matte` so type and UI can sit behind them.**
Never let text-to-video invent the world.

### 6. Stills of every beat before animating

Mel: "i wish you had sent me stills of each scene first so we could plan."

- For each beat, send finished-looking 1920x1080 frames with the real UI placed in them, often 2 to 5 frames per beat ("7a", "7b", "7c"), plus one line on what moves.
- Offer options when you're unsure. Build only the frames she picks.
- Then animate the whole beat and send the cut.

### 7. Motion and type

- **Type:** one calm line, about 68 px on a 1080p frame, medium weight, word by word, no commas. Never chat bubbles, boxes or giant words ("why are you type animations so bad... we are going for premium").
- **Transitions come from the scene.** Push into the laptop lid, the washer door or her cream jacket, and come out of the next shot still rushing forward. Mel: "the speed between scenes could be increase with like a push in animation", then "omg the speed is perfect now". Match that pace from then on.
- **UI acts on the shot:** a search bar shows 0 results and she's sad, then "Right here" and the wall fills while her hair changes colour. A click on a purple suit cycles three outfits. The real side panel slides in at the same slant as the cards, and the cursor clicks the tool's tab.
- **The picture acts out the words.** The line says "sixty seconds", so the mirror counts 00:00:60 down to zero.
- **Show every kind of input the tool takes** (photos, links, screenshots, videos). Check the product's code for what's really supported.
- **Payoffs are big.** A table with connecting lines was "not exciting enough". The style guide became full-height colour still-lifes instead.
- 3D where it helps: chunky spinning AI logo tiles in a chat box.

### 8. Sound design

- Lay real sound under every shot: the kitchen hum, laundry machines, salon foils, crowd footsteps that swell, whips and thuds on the push-ins.
- Kling adds its own music to clips. Drop the clip's sound.
- Build the mix from layers placed in seconds (`tools/mix.py` is the final one). Mix in batches of 60, because one huge ffmpeg mix hangs or cuts off the end.

### 9. Ship

- Mel wanted the whole film, not a short cut.
- Web copy: H.264 high profile, CRF 24, maxrate 3M, +faststart, AAC 128k. That made 25 MB for 75 s. Add a poster frame from 0.05 s and `preload="none"`. No video host is needed.
- On the App Shells site, pushing to main deploys, so push only on Mel's own yes.

## Money

State the cost before every paid step, and give a running total ("you've used about $5.68 on the hook"). Make photos one at a time. Stop after two misses on the same shot and ask.

| Step | Service | Cost |
|---|---|---|
| Photo or photo edit | OpenRouter, gemini-3-pro-image | about $0.14 each |
| Clip | fal.ai, Kling 4.0 at 1080p | $0.235 a second (3 s $0.70, 4 s $0.94) |
| Voices and sound effects | ElevenLabs | credits (about 2,400 for the whole film) |
| 3D, sparkles, cut-outs, recordings, renders | on the Mac | free |

The App Shells film: 41 photos ($5.70), 21 clips ($16.21; 4 of them from a rejected first look), about 2,400 ElevenLabs credits.
Higgsfield was ruled out as too expensive for this.

## How Mel gives notes, and what to do

- "wtf", "lame", "whack": the idea is wrong, not the polish. Go back to stills with a new idea, and look at her reference again.
- "meh... can still be improved": keep the idea and make it bigger or more complete.
- "omg", "in love", "next!!!": lock it. Never touch an approved beat unless she asks.
- "Yes, animate them" or "Yes, make it": spend only what you quoted.
- She sends a screenshot with a note: fix that exact frame.

## Before showing any cut

- Watch it at full speed with sound. Check every line against the on-screen words with speech-to-text.
- No dead air. Nobody's lips move. No other brands' logos up close (clean them out with an edit). No private rows from the app (Admin, account, Experiments).
- Numbers on screen are true or deliberately round (the wall had 715 picks, so the screen says "Endless", not "12k").
- Text never touches the frame's edges.
