#!/usr/bin/env python3
"""Make still images on the Mac through OpenRouter (Nano Banana and friends), cheaper than Higgsfield.

    tools/img.py check                 # is the key in .env accepted? how much is left?
    scripts/openrouter-image/img.py models                # image models and about what one picture costs
    scripts/openrouter-image/img.py gen "prompt" --ref face.png --aspect 9:16 --out DIR --name front-smile
    scripts/openrouter-image/img.py batch jobs.json       # many pictures, one price, one question

It shows the price and asks before spending (--yes skips the question; with no terminal it
stops after the price). Each picture is saved with a .json next to it (prompt, model,
references, cost), so a character's pictures never have to be made again.

The key goes in tools/.env as OPENROUTER_IMAGE_KEY. Use a key of its own
with a credit limit, never the app's key: the app's proxy spends from that one.

jobs.json for batch:
    {"out": "<project>/stills", "model": "nano", "aspect": "1:1",
     "refs": ["foxy-ref.jpg"],                       # used by every job unless a job sets its own
     "jobs": [{"name": "front", "prompt": "..."}, {"name": "side", "prompt": "...", "refs": [...]}]}
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "output"
API = "https://openrouter.ai/api/v1"

# Short names. "nano" is the default: cheapest, and good at keeping one face the same.
MODELS = {
    "nano": "google/gemini-2.5-flash-image",
    "nano2": "google/gemini-3.1-flash-image",
    "pro": "google/gemini-3-pro-image",
    "gpt": "openai/gpt-5-image",
    "gpt-mini": "openai/gpt-5-image-mini",
}
# About how many image tokens one picture costs (OpenRouter bills pictures as tokens).
# Gemini: ~1290 for 1K; Pro ~1120 up to 2K and ~2000 at 4K. GPT high quality portrait ~6200.
IMAGE_TOKENS = {
    "google/gemini-2.5-flash-image": {"1K": 1290},
    "google/gemini-3.1-flash-image": {"1K": 1290, "2K": 1680, "4K": 2520},
    "google/gemini-3-pro-image": {"1K": 1120, "2K": 1120, "4K": 2000},
    "openai/gpt-5-image": {"1K": 6200},
    "openai/gpt-5-image-mini": {"1K": 6200},
}
ASPECTS = ["1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9"]


def key() -> str:
    k = os.environ.get("OPENROUTER_IMAGE_KEY", "")
    env = HERE / ".env"
    if not k and env.exists():
        for line in env.read_text().splitlines():
            if line.strip().startswith("OPENROUTER_IMAGE_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not k:
        sys.exit(f"No key. Put OPENROUTER_IMAGE_KEY=<key> in {env} (a key of its own, with a credit limit).")
    return k


def call(path: str, body: dict | None = None, timeout: int = 300) -> dict:
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {key()}", "Content-Type": "application/json",
                                          "X-Title": "Shorties image tool"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"OpenRouter said {e.code}: {e.read().decode(errors='replace')[:400]}")


def model_id(name: str) -> str:
    return MODELS.get(name, name)


def prices() -> dict:
    with urllib.request.urlopen(API + "/models", timeout=60) as r:
        return {m["id"]: m.get("pricing", {}) for m in json.load(r)["data"]}


def price_one(mid: str, size: str, n_refs: int, table: dict) -> float:
    p = table.get(mid)
    if not p:
        sys.exit(f"{mid} isn't on OpenRouter's list. Try: {', '.join(MODELS)}")
    img_out = float(p.get("image_output") or p.get("completion") or 0)
    sizes = IMAGE_TOKENS.get(mid, {"1K": 1290})
    toks = sizes.get(size) or max(sizes.values())
    img_in = float(p.get("image") or p.get("prompt") or 0)
    # Each reference picture is roughly 260-1300 input tokens; count the high end.
    return toks * img_out + n_refs * 1300 * img_in + 400 * float(p.get("prompt") or 0)


def data_url(path: str) -> str:
    f = Path(path).expanduser()
    if not f.exists():
        sys.exit(f"Can't find {f}")
    mime = mimetypes.guess_type(f.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(f.read_bytes()).decode()}"


def ask(total: float, count: int, mid: str, yes: bool) -> None:
    print(f"{count} picture(s) on {mid}: about ${total:.2f} (${total / max(count, 1):.3f} each).")
    if yes:
        return
    if not sys.stdin.isatty():
        sys.exit("Stopped before spending. Run again with --yes once it's approved.")
    if input("Go ahead? [y/N] ").strip().lower() not in ("y", "yes"):
        sys.exit("Nothing spent.")


def generate(job: dict, mid: str, aspect: str, size: str, out: Path) -> dict:
    content = [{"type": "text", "text": job["prompt"]}]
    content += [{"type": "image_url", "image_url": {"url": data_url(r)}} for r in job.get("refs", [])]
    body = {"model": mid, "modalities": ["image", "text"], "messages": [{"role": "user", "content": content}],
            "image_config": {"aspect_ratio": aspect, "image_size": size}, "usage": {"include": True}}
    t = time.time()
    res = call("/chat/completions", body)
    msg = (res.get("choices") or [{}])[0].get("message", {})
    images = msg.get("images") or []
    cost = (res.get("usage") or {}).get("cost")
    if not images:
        print(f"  {job['name']}: no picture came back ({(msg.get('content') or '')[:200]!r}), cost ${cost or 0:.3f}")
        return {"name": job["name"], "ok": False, "cost": cost}
    out.mkdir(parents=True, exist_ok=True)
    saved = []
    for i, im in enumerate(images):
        url = im["image_url"]["url"]
        head, b64 = url.split(",", 1)
        ext = "jpg" if "jpeg" in head else "webp" if "webp" in head else "png"
        f = out / (f"{job['name']}.{ext}" if len(images) == 1 else f"{job['name']}-{i + 1}.{ext}")
        if f.exists():
            f = f.with_name(f"{f.stem}-{time.strftime('%H%M%S')}{f.suffix}")
        f.write_bytes(base64.b64decode(b64))
        saved.append(f)
    side = {"prompt": job["prompt"], "model": mid, "aspect": aspect, "size": size,
            "refs": [str(Path(r).expanduser()) for r in job.get("refs", [])],
            "cost_usd": cost, "made": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t, 1)}
    for f in saved:
        f.with_suffix(".json").write_text(json.dumps(side, indent=2) + "\n")
        print(f"  {f}  (${cost or 0:.3f})")
    return {"name": job["name"], "ok": True, "cost": cost, "files": [str(f) for f in saved]}


def run(jobs: list[dict], mid: str, aspect: str, size: str, out: Path, yes: bool) -> None:
    if aspect not in ASPECTS:
        sys.exit(f"Aspect must be one of {', '.join(ASPECTS)}")
    table = prices()
    ask(sum(price_one(mid, size, len(j.get("refs", [])), table) for j in jobs), len(jobs), mid, yes)
    spent = 0.0
    for j in jobs:
        spent += generate(j, mid, aspect, size, out).get("cost") or 0
    print(f"Done. Spent ${spent:.3f}. Files in {out}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("models")
    g = sub.add_parser("gen")
    g.add_argument("prompt")
    g.add_argument("--ref", action="append", default=[], help="reference picture (repeat for more)")
    b = sub.add_parser("batch")
    b.add_argument("file")
    for s in (g, b):
        s.add_argument("--model", help=f"{', '.join(MODELS)} or a full OpenRouter id (default nano)")
        s.add_argument("--aspect", help="default 1:1 (9:16 for Reels shots)")
        s.add_argument("--size", help="1K, 2K or 4K (default 1K)")
        s.add_argument("--out", help="folder to save into (default scripts/openrouter-image/output)")
        s.add_argument("--yes", action="store_true", help="don't ask before spending")
    g.add_argument("--name", default=time.strftime("img-%Y%m%d-%H%M%S"))
    a = p.parse_args()

    if a.cmd == "check":
        d = call("/key", timeout=30).get("data", {})
        left = d.get("limit_remaining")
        print(f"Key works. Used ${d.get('usage', 0):.2f}; "
              + (f"${left:.2f} left of its ${d.get('limit'):.2f} limit." if left is not None else "no credit limit on this key."))
        if left is None:
            print("Set a limit on it at openrouter.ai/settings/keys so it can't drain the account.")
    elif a.cmd == "models":
        table = prices()
        for short, mid in MODELS.items():
            print(f"{short:9} {mid:34} about ${price_one(mid, '1K', 0, table):.3f} a picture (1K)")
    elif a.cmd == "gen":
        run([{"name": a.name, "prompt": a.prompt, "refs": a.ref}], model_id(a.model or "nano"),
            a.aspect or "1:1", a.size or "1K", Path(a.out).expanduser() if a.out else OUTPUT, a.yes)
    else:
        spec = json.loads(Path(a.file).read_text())
        jobs = [{**j, "refs": j.get("refs", spec.get("refs", []))} for j in spec["jobs"]]
        run(jobs, model_id(a.model or spec.get("model", "nano")), a.aspect or spec.get("aspect", "1:1"),
            a.size or spec.get("size", "1K"), Path(a.out or spec.get("out") or OUTPUT).expanduser(), a.yes)


if __name__ == "__main__":
    main()
