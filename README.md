# launch-film

A Claude skill for making a product launch film the way the App Shells "Watch demo" film was made (Dec 2026, 75 s, 16:9).

- `SKILL.md`: the process, step by step, with what to get approved at each step, the look, and the costs.
- `reference/app-shells-film.md`: the App Shells film beat by beat, and the real timeline of what got rejected and what landed.
- `reference/prompts.md`: the photo, fix-edit and clip prompt shapes that worked.
- `reference/tools.md`: how to run each tool.
- `tools/`: voice (ElevenLabs), music cutting, photos (OpenRouter), clips (fal.ai Kling 4.0), page recording, cut-outs (Apple Vision), the HTML stage and frame-by-frame renderer, the join and the sound mix.
- `examples/`: the approved script, the voiced lines, a clip prompt file, a photo record and one scene file.

## Install

```bash
ln -s "$PWD" ~/.claude/skills/launch-film
cp tools/.env.example tools/.env   # then add FAL_KEY, ELEVENLABS_API_KEY, OPENROUTER_IMAGE_KEY
cd tools && npm install
```

## What the App Shells film cost

41 photos about $5.70 (OpenRouter), 21 clips $16.21 (fal.ai), about 2,400 ElevenLabs credits. About $22 in all.

Made by [Subbie World](https://github.com/subbieworld). MIT license.
