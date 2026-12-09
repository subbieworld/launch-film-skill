#!/usr/bin/env python3
"""Turn stills into short camera-move clips on fal.ai (image-to-video), one at a time.

    python3 video.py "<clips folder>/prompts.json" A-orbit          # price check only, spends nothing
    python3 video.py "<clips folder>/prompts.json" A-orbit --yes    # make it

prompts.json: {"model": "fal-ai/kling-video/v2.5-turbo/pro/image-to-video", "duration": "5", "negative": "...",
               "clips": [{"name": "A-orbit", "image": "../stills/A-final.png", "prompt": "..."}]}
Image paths are relative to prompts.json. The clip lands next to it as <name>.mp4, with <name>.json (prompt, model,
request id) so it can be found and made again. The key is FAL_KEY in tools/.env (never in chat).
"""
import base64, json, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path

ENV = Path(__file__).resolve().parent / ".env"
# Fill in from the model's page on fal.ai once confirmed; until then the script says to check there.
PRICE_PER_SECOND = {"kling/v4": 0.235,  # 1080p, no sound, fal.ai page 2026-12-07
                    "kling-video/v2.5-turbo/pro": 0.07}  # fal.ai page 2026-12-03: $0.35 for 5 s, $0.07 each extra second


def key():
    for line in ENV.read_text().splitlines():
        if line.startswith("FAL_KEY=") and line.split("=", 1)[1].strip():
            return line.split("=", 1)[1].strip().strip('"')
    sys.exit(f"No FAL_KEY yet in {ENV}")


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Key {key()}", "Content-Type": "application/json"},
                                 method="POST" if body is not None else "GET")
    try:
        return json.loads(urllib.request.urlopen(req, timeout=120).read())
    except urllib.error.HTTPError as e:
        sys.exit(f"fal.ai {e.code}: {e.read()[:400]!r}")


def as_jpg(img):
    jpg = subprocess.run(["ffmpeg", "-v", "error", "-i", str(img), "-vf", "scale='min(1920,iw)':-2", "-q:v", "2",
                          "-f", "image2", "-c:v", "mjpeg", "-"], capture_output=True, check=True).stdout
    return "data:image/jpeg;base64," + base64.b64encode(jpg).decode()


def main():
    spec_path, name = Path(sys.argv[1]), sys.argv[2]
    spec = json.loads(spec_path.read_text())
    clip = next(c for c in spec["clips"] if c["name"] == name)
    model, secs = spec["model"], int(clip.get("duration", spec.get("duration", "5")))
    rate = next((v for k, v in PRICE_PER_SECOND.items() if k in model), None)
    print(f"{name}: {model}, {secs} s" + (f", about ${rate * secs:.2f}" if rate else ", price: check fal.ai"))
    if "--yes" not in sys.argv:
        print("Price check only. Add --yes to make it.")
        return

    if "image" not in clip:  # text-to-video (Kling 4): words only
        body = {"prompt": clip["prompt"], "duration": secs, "resolution": spec.get("resolution", "1080p"), "aspect_ratio": "16:9"}
        if clip.get("refs"):  # reference-to-video: pictures the prompt calls @Image1, @Image2, ...
            model, body["image_urls"] = "kling/v4/reference-to-video", [as_jpg((spec_path.parent / r).resolve()) for r in clip["refs"]]
    elif model.startswith("kling/v4") or clip.get("start"):  # Kling 4 from a still: the picture is the first frame
        model = "kling/v4/image-to-video"
        body = {"prompt": clip["prompt"], "start_image_url": as_jpg((spec_path.parent / clip["image"]).resolve()),
                "duration": secs, "resolution": spec.get("resolution", "1080p")}
        if clip.get("end"):  # the picture the clip lands on
            body["end_image_url"] = as_jpg((spec_path.parent / clip["end"]).resolve())
    else:
        # The still goes up as a JPEG data URI (fal accepts data URIs for image_url).
        img = (spec_path.parent / clip["image"]).resolve()
        jpg = subprocess.run(["ffmpeg", "-v", "error", "-i", str(img), "-vf", "scale='min(1920,iw)':-2", "-q:v", "3",
                              "-f", "image2", "-c:v", "mjpeg", "-"], capture_output=True, check=True).stdout
        body = {"prompt": clip["prompt"], "image_url": "data:image/jpeg;base64," + base64.b64encode(jpg).decode(),
                "duration": str(secs), "negative_prompt": spec.get("negative", ""), "cfg_scale": 0.5}
    job = call(f"https://queue.fal.run/{model}", body)
    print("queued", job.get("request_id"))
    t0 = time.time()
    while True:
        st = call(job["status_url"])
        if st.get("status") == "COMPLETED":
            break
        if time.time() - t0 > 900:
            sys.exit("Still not done after 15 minutes; request id " + job.get("request_id", ""))
        time.sleep(8)
    res = call(job["response_url"])
    out = spec_path.parent / f"{name}.mp4"
    urllib.request.urlretrieve(res["video"]["url"], out)
    (spec_path.parent / f"{name}.json").write_text(json.dumps({"model": model, "duration": secs, "image": clip.get("image"),
        "prompt": clip["prompt"], "request_id": job.get("request_id"), "made": time.strftime("%Y-%m-%d %H:%M"),
        "seconds_waited": round(time.time() - t0)}, indent=1))
    print(f"saved {out} after {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
