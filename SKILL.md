---
name: launch-film
description: Plan and produce product launch films with approved storyboards, real product UI, consistent characters, configurable speech and video providers, and local editing tools. Use for launch videos, demo films, product films, and website hero videos.
---

# Launch film

Use this skill in Codex or Claude Code. Resolve bundled `tools/`, `reference/`, and
`examples/` paths relative to this SKILL.md, not the user's project directory.
Keep generated media in the user's film folder, outside the installed skill.

The original App Shells film is the worked example, not a mandatory brand style.
Preserve the user's product, audience, wording, character references, approved
beats, visual system and authorization. A silent lifestyle film does not need a
narrator, surreal scenes or constant music merely because the example uses them.

## Start with what is already known

Read the product's current site or source and any supplied brand/reference files.
Establish placement, aspect ratio, runtime, deliverables and budget only where
missing. Use demo data and real UI captures; never invent product functionality
or fabricate UI as evidence. Keep generated supporting footage separate from UI.

For the original creative approach and approval history, read
[original-workflow.md](reference/original-workflow.md) and
[app-shells-film.md](reference/app-shells-film.md). Read
[prompts.md](reference/prompts.md) before authoring photographic prompts, adapting
its scene and motion guidance to the current brief.

## Choose providers before generation

Read [providers.md](reference/providers.md) for configuration, endpoint limits,
local Kokoro setup, connected-tool routing and examples. Read
[tools.md](reference/tools.md) before executing bundled helpers. Use
`tools/check_setup.py` with the selected speech/video route to diagnose missing
local tools or keys without generation; then preview the actual film config.

- Speech: ElevenLabs, local Kokoro, or another OpenAI-compatible speech server.
  Voice IDs and acting controls differ by provider; cast and audition accordingly.
- Video: fal.ai or Runway. Discover the connected provider's available tools and
  read its instructions. Prefer those tools when sufficient. A ChatGPT connection
  does not create credentials for the Python scripts or prove tool availability
  in another session. Do not assume particular connector tool names.
- Runway connector calls use the connected account's credits. The REST script
  uses a separate developer API account/key and balance. Do not silently switch
  billing routes. fal requests likewise use the selected connection or API key.
- Keep provider and model explicit. Check current model capabilities and pricing
  before a paid step. Count image preparation, reference inputs, audio, retries
  and finishing separately; do not equate USD, API credits and app credits.
- Honor the user's existing generation authorization and budget. Preview the
  concrete cost/settings, then proceed within that scope without repeating
  approval questions. Ask when a provider/budget change falls outside it. Never
  treat installing this skill as authorization to generate media or publish.

## Production sequence

1. **Script:** begin with the customer's problem, show the product's real role,
   then land the payoff and agreed call to action. Keep exact approved copy and
   actual product answers intact; identify unverified claims before filming.
2. **Sound, if requested:** cast voices, review takes, check the spoken words
   against the script and plan music/SFX. Lock timing from the actual audio, not
   word-count estimates. `voice.py` preserves `rough.mp3` and `timing.json` across
   providers; switching voices requires explicit regeneration of cached takes.
3. **Stills:** compose each scene before animating it. Use original identity
   references across shots; retain wardrobe, props and scene geography. Record
   what moves in each frame. For a new direction, obtain storyboard approval;
   don't reopen already approved frames without a reason.
4. **Motion:** animate one approved shot first, inspect it, then continue the
   approved sequence. Check natural motion, face/hand stability, clothing and
   frame composition. Use the chosen provider's supported input controls; do
   not silently discard an end frame, references or requested resolution.
5. **Edit:** build around the user's visual system. Use real UI recordings when
   required. The bundled HTML stage is the App Shells example; adapt it per film
   or use the user's established editor/Remotion project. Keep clips, overlays,
   sound and typography separately editable.
6. **Review and deliver:** watch native-speed motion and listen where audio is
   present. Inspect sampled frames and every cut for continuity, text readability,
   real product facts and the CTA. Verify duration, aspect ratio, codecs and audio.
   Save the finished file, preview and source metadata. Publish only when requested.

## Jobs and iteration

The script tools preview generation by default. Use `--yes` only for an authorized
concrete generation. Video manifests are saved immediately; `--resume` polls and
downloads without submitting again. A lost submission response requires checking
the provider dashboard, not an automatic repeat. Give deliberate new takes unique
names and preserve approved media. Stop after two misses on the same shot to
reassess references or prompting rather than spend through a retry loop.

Keep a per-film record of provider/model, inputs, task IDs, estimated/actual cost
and local output paths. A submitted task is not a downloaded clip; a downloaded
clip is not an approved final. Clearly report any checks or live integrations
that could not be exercised.
