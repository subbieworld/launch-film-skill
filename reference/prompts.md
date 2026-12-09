# Picture and clip prompts

These are the prompt shapes that worked for the App Shells film. Copy the shape, not the words.
If Mel has the prompt-builder skill (`seedance-prompt-structure`), run clip prompts through it as well.

## Photos (OpenRouter, google/gemini-3-pro-image, 16:9, 2K, about $0.14)

### A new photo

Name the film stock first, then the person, the place, the moment, the skin, the clutter and the framing, then what must not be in it.

> Candid 35mm film photograph, Kodak Vision3 500T, slightly underexposed, fine grain. The same woman as in the reference photo (*who she is in a few words*) sits at a small kitchen table in her real, lived-in city apartment in the evening, one knee pulled up on the chair, leaning in toward an old open laptop with her fingers just landing on the keys, mouth closed, about to grin. *(What she wears.)* Real unretouched skin: visible pores, slight shine on the forehead and nose, a few small blemishes, faint under-eye circles, tiny hairs, uneven tone. Low orange sun comes sideways through one window with a crooked blind, the rest of the room is dim. On the table: a half-eaten bowl of cereal, a tangled charger, unopened mail, a chipped mug. Behind her: mismatched cupboards with scuffed paint, an old fridge covered in takeaway menus and photos, dishes drying, a plant that needs water. Nothing matches, nothing is staged. Shot from across the table at eye level, 35mm lens, she is right of centre, darker empty kitchen on the left. No brand logos, no readable text.

What makes it work:
- **A reference photo for every face** that has to come back (`refs`), so a character looks the same in every shot.
- **Mouth closed** in every photo, because the photo becomes a clip and nobody may look like they're talking.
- **Leave empty space** where the type or the UI will go ("plenty of empty dark space above her phone").
- **Things don't match:** different cars, different shops, clutter. Mel: "some of the scene looks too perfect".
- **The same place twice:** pass the earlier photo as a reference and say "a new photo in the same laundromat as the reference, same evening, same film look, same man".

### A fix edit

Say "change only", list the one or two changes, then "keep everything else exactly the same" and list what that means.

> Edit this photo. Change only two things: her lips are now fully closed in a small private smile, no teeth showing, and instead of the tank top she wears a worn-out, oversized, thick faded black cotton T-shirt with a stretched collar, no print. Keep everything else exactly the same: her face, skin texture, pose, hands, laptop, kitchen, light, colours, framing and film grain.

Use fix edits to: close lips, change clothes, swap one person to match another shot, clean out brand logos, empty a clothesline so the app's cards can fly onto it.

## Clips (fal.ai, Kling 4.0 image-to-video, 1080p, 3 or 4 s)

Four blocks, always in this order.

> Real 35mm live-action film, one continuous take, natural speed.
>
> ACTION: *what each person does, second by second, with small real moves (typing, leaning in, a blink, eyes sliding sideways).* Her lips stay closed and still the whole time. She does not talk, does not mouth words, does not open her mouth.
>
> CAMERA: *locked off on a tripod, completely still* — or — *handheld by a calm operator, tiny natural sway, drifting slowly to the left and slightly in, so the mug slides past in the foreground.*
>
> KEEP: the same face, the same unretouched skin with pores and shine, same clothes, same room, same light, same film grain. *(The objects that must stay put.)* No one else, no text, no slow motion, no cuts.

What makes it work:
- **3 seconds is enough for one line.** 4 seconds for a wider beat. Never pay for 5 s you won't use.
- **The lips line goes in every clip,** even when nobody's face is close.
- **Lock the camera** when you'll add your own push-in in the edit, or when type and UI sit on top. Let it drift only when the move is the point.
- **A start and an end picture** (`"end"` in prompts.json) when the shot has to land on an exact frame, like the purple crowd.
- **Crowds:** name every few people and what each does in their own way, so they don't all walk alike.
- Kling adds music. Throw the clip's sound away.
- A clip takes 2 to 9 minutes. Run several at once in the background.

## Text-to-video

Only for a first test of a look. It invents the world: identical cars, shops that make no sense, plastic skin. Mel rejected those details. From then on every shot started from a photo she'd approved.
