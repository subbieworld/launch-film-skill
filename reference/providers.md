# Provider configuration

The shared skill works in Codex and Claude Code. Select providers per film; no
provider credentials are required to read the skill or preview script requests.
All Python helpers use the standard library plus ffmpeg/ffprobe for media work.

## Connected tools or scripts

If fal or Runway is connected, discover its actual tools, follow its instructions,
verify the account/model, and use it for supported requests. Record the returned
task ID and download the final media into the film folder. Never pass a local
path as a remotely accessible URL; use the connector's upload flow.

The scripts are an alternative when a connector cannot perform the request. They
read environment variables first, then `tools/.env`. Connecting a service to
ChatGPT does **not** supply these keys. Runway REST uses `RUNWAYML_API_SECRET`
and a **separate developer API balance**, not subscription/MCP credits. Select
the billing route deliberately; never use API billing as an invisible fallback.

## Speech: ElevenLabs, local Kokoro, or a compatible server

Add `speech` to the existing `lines.json`. Legacy files default to ElevenLabs.
Use provider-specific cast `voices` so switching cannot reuse an ElevenLabs ID
as a Kokoro voice. A legacy cast `voice` is accepted only for the provider selected in the file
(default ElevenLabs). A CLI switch requires a `voices` entry for the target provider;
an unrelated voice ID is never reused. Per-provider `models` overrides a legacy
cast `model`, which applies only to the file's original provider.

```json
{
  "speech": {
    "provider": "kokoro",
    "providers": {
      "elevenlabs": {"model": "eleven_v4"},
      "kokoro": {"base_url": "http://localhost:8880/v1", "model": "kokoro"},
      "openai-compatible": {
        "base_url": "http://localhost:8000/v1",
        "model": "your-installed-model",
        "api_key_env": "TTS_API_KEY"
      }
    }
  },
  "cast": {
    "N": {
      "voices": {"elevenlabs": "YOUR_VOICE_ID", "kokoro": "af_heart", "openai-compatible": "YOUR_SERVER_VOICE"}
    }
  },
  "lines": [{"who": "N", "text": "[calm] Your next move, clear.", "spoken_text": "Your next move, clear."}]
}
```

```bash
python3 tools/voice.py /path/to/film --provider kokoro
python3 tools/voice.py /path/to/film --provider kokoro --yes
python3 tools/voice.py /path/to/film --provider elevenlabs --redo all --yes
```

The first command previews without requests or writes. `--dry-run` forces preview
even when `--yes` is present. A normal invocation also always previews; use
`--yes` to rebuild timing/mixes from cached takes without generating new speech. `--redo 7` and `--redo 1,3` still work. Existing takes
with a changed text/provider/model/voice are rejected until explicitly selected
for redo. Legacy takes without metadata are reused only in the ElevenLabs route.
Raw takes stay at `lines/NN-who.mp3`; tightened copies, `rough.mp3` and `timing.json`
retain the original editing contract. Timing is recomputed from actual audio.

Kokoro runs via an already running [Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI)
server on `http://localhost:8880/v1` by default. For an optional CPU Docker setup:

```bash
docker run --rm -p 127.0.0.1:8880:8880 ghcr.io/remsky/kokoro-fastapi-cpu:latest
```

This downloads a container/model and uses local compute; it is a separate setup
step, not performed by `voice.py`. On Apple Silicon, consult the server's current
installation instructions for native/MPS options. `KOKORO_BASE_URL` can override
the default and `KOKORO_API_KEY` is optional when the server enables authentication.

Other engines work through `openai-compatible` if they implement
`POST /audio/speech` under their base URL, accepting `model`, `voice`, `input`,
`speed`, and `response_format: mp3`, and returning audio bytes. Set model/voice to
the server's actual supported values. `TTS_BASE_URL` can supply the URL; model is
required in configuration. `speech.options` can add engine-specific request
fields; core routing/text/format fields cannot be overridden by options.

ElevenLabs acting tags are not portable. Non-ElevenLabs routes use `spoken_text`
when provided; otherwise they strip square-bracket directions by default. Set
`strip_acting_tags: false` only when the engine supports your tags. Review the
actual spoken words; no provider is guaranteed to preserve all pronunciations.
`speed` controls synthesis; existing cast `tempo` remains a later ffmpeg adjustment.

### Sound effects are separate

Kokoro is a speech engine, not an SFX generator. Supply SFX recordings explicitly:

```json
{"who": "SFX", "file": "sound/scratch.wav", "text": "DJ scratch"}
```

Or choose `"sound_effects": {"provider": "elevenlabs"}` to authorize that provider
as part of the film's approved sound plan. The legacy ElevenLabs route retains
ElevenLabs SFX by default. Kokoro/compatible routes fail preflight if an SFX line
has no file and ElevenLabs was not explicitly selected; they never silently send
the sound plan to a paid service. All lines, required local tools and required ElevenLabs credentials are preflighted
before generating, including when only a later SFX line needs the key.

## Video: fal or Runway

Keep a shared `prompts.json` with provider overrides (see
[`examples/prompts-providers.json`](../examples/prompts-providers.json)):

```json
{
  "provider": "fal",
  "duration": 5,
  "aspect_ratio": "9:16",
  "providers": {
    "fal": {"model": "fal-ai/kling-video/v2.5-turbo/pro/image-to-video"},
    "runway": {"model": "gen4_turbo", "resolution": "720p"}
  },
  "clips": [{"name": "approach-v1", "image": "../stills/approach.png", "prompt": "A slow tracking shot as she walks naturally. Same face and clothing."}]
}
```

```bash
python3 tools/video.py /path/to/film/clips/prompts.json approach-v1 --provider fal
python3 tools/video.py /path/to/film/clips/prompts.json approach-v1 --provider runway
# After choosing a provider and authorizing the quoted generation:
python3 tools/video.py /path/to/film/clips/prompts.json approach-v1 --provider runway --yes
# If polling or downloading was interrupted:
python3 tools/video.py /path/to/film/clips/prompts.json approach-v1 --resume
```

Preview does not read image bytes, upload, contact providers or require keys.
`--provider` overrides the file selection; `--model` overrides its model. Provider
overrides win over top-level fields. On a provider switch, the prior model,
resolution and pixel ratio are discarded before applying the new override.
Common duration/aspect/prompt stay the same. Unsupported inputs fail before
submission instead of silently losing fidelity or switching to a paid alternative.

The REST adapter intentionally covers a small tested set of payload contracts:

| Route | Supported inputs | Output/constraints |
|---|---|---|
| fal Kling 4 (`kling/v4/...`) | Text, starting image, optional end, or `refs` | 3–30 seconds; adapter supports 720p/1080p; native audio has no off switch |
| fal Kling 2.5 Turbo Pro | Starting image and optional end | 5/10 seconds; silent |
| Runway `gen4_turbo` | Starting image | 5/10 seconds; silent, native 720p |
| Runway `gen4.5` | Starting image | 2–10 seconds; silent, native 720p |

Use connected tools for other models or add a tested adapter from that model's
current API schema. API IDs differ from connector IDs (`gen4_turbo` is not
`gen-4-turbo`). Relative images resolve against `prompts.json`; HTTPS image URLs
also work. Runway aspect names map to pixel ratios such as `9:16` → `720:1280`.
For fal image-to-video, the starting image establishes aspect ratio; prepare it
in the target format. Kling 4 has no `generate_audio` control in its published
schema: discard the native soundtrack during editing if the film is silent.
The Kling 2.5 adapter maps `end` to its actual `tail_image_url` field.

`<name>.json` records submission intent before POST, then the job ID and status
URLs immediately after acceptance, so a timeout can resume without repaying.
It is saved alongside `<name>.mp4`; intentional new takes need new names.
Resume uses the manifest even if the prompts file was moved or edited: pass a
prompts path in the same folder. It refreshes output URLs through the task endpoint
before download, since signed URLs can expire. Missing local credentials/tools
fail before creating a submission manifest.
If status remains `SUBMITTING` with no job ID, check the provider dashboard: a
lost HTTP response may still have created a charged job. Do not blindly repeat.
Keep manifests private: they may include temporary signed asset URLs, but never
API keys. There is no automatic provider fallback or paid retry.

Estimates are dated reference rates, not price guarantees. Check current pricing
for the exact model/inputs before spending. Runway API credits are not USD and do
not draw on app credits. The script's supported image-to-video paths do
not include paid upscaling, voice, still preparation or regenerations.

API references checked December 2026:
- [Runway API](https://docs.dev.runwayml.com/api/)
- [Runway pricing](https://docs.dev.runwayml.com/guides/pricing/)
- [Runway MCP billing](https://help.runwayml.com/hc/en-us/articles/51931843164691-Connecting-to-Runway-MCP)
- [Separate Runway API billing](https://help.runwayml.com/hc/en-us/articles/50683115755155-Runway-API-FAQs)
- [fal Kling 4](https://fal.ai/models/kling/v4/image-to-video)
- [Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI)

## Setup check

From the repository root, run:

```bash
python3 tools/check_setup.py --speech kokoro --video fal --transport connected
python3 tools/check_setup.py --speech elevenlabs --video runway --transport api
```

Only the selected routes are checked. Connected video routes need no script key.
The check reports installed binaries and configured key presence, with values
hidden; it never contacts a service or verifies a model/server/account. Follow it
with the actual project's voice/video preview to validate provider settings.

## Offline checks

Run `python3 -m unittest discover -s tests -v` from the repo root. The provider
tests mock remote calls and use temporary local audio; they do not spend credits
or assert that a live model sounds/looks good. Live account smoke tests are a
separate, budgeted generation task.
