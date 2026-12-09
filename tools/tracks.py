#!/usr/bin/env python3
"""Link ./heads detections into smooth tracks, one per person, leaving out the one in the cream jacket.
   python3 tracks.py heads.json tracks.json"""
import json, math, sys
h = json.load(open(sys.argv[1])); F = [h[k] for k in sorted(h)]; live, done = [], []
for f, boxes in enumerate(F):
    boxes = [b for b in boxes if b[4] < 0.35 or b[5] > 0.35]  # not her
    pairs = sorted((math.hypot(t["x"] + t["vx"] * (f - t["f"]) - b[0], t["y"] + t["vy"] * (f - t["f"]) - b[1]) / t["w"], i, j) for i, t in enumerate(live) for j, b in enumerate(boxes) if 0.6 < b[2] / t["w"] < 1.7)
    ui, uj = set(), set()
    for d, i, j in pairs:
        if d > 0.55 or i in ui or j in uj: continue
        ui.add(i); uj.add(j); t, b = live[i], boxes[j]; g = f - t["f"]
        t["vx"] = 0.6 * t["vx"] + 0.4 * (b[0] - t["x"]) / g; t["vy"] = 0.6 * t["vy"] + 0.4 * (b[1] - t["y"]) / g
        t.update(x=b[0], y=b[1], w=b[2], f=f); t["o"][f] = b[:3]
    live += [dict(x=b[0], y=b[1], w=b[2], vx=0, vy=0, f=f, o={f: b[:3]}) for j, b in enumerate(boxes) if j not in uj]
    done += [t for t in live if f - t["f"] > 6]; live = [t for t in live if f - t["f"] <= 6]
out = []
for t in done + live:
    k = sorted(t["o"]); 
    if len(k) < 6 or len(k) / (k[-1] - k[0] + 1) < 0.35: continue
    if k[-1] >= len(F) - 8: t["o"][len(F) - 1] = t["o"].get(len(F) - 1, t["o"][k[-1]]); k = sorted(t["o"])
    raw = []
    for a, b in zip(k, k[1:]): raw += [[t["o"][a][c] + (t["o"][b][c] - t["o"][a][c]) * (i - a) / (b - a) for c in range(3)] for i in range(a, b)]
    raw.append(t["o"][k[-1]]); n = len(raw); p = []
    for i in range(n):
        ws = [(math.exp(-((i - j) ** 2) / (2 * 1.8 ** 2)), raw[j]) for j in range(max(0, i - 5), min(n, i + 6))]; s = sum(w for w, _ in ws); m = sum(w * (j) for (w, _), j in zip(ws, range(max(0, i - 5), min(n, i + 6)))) / s
        sl = [(raw[min(n - 1, i + 2)][c] - raw[max(0, i - 2)][c]) / max(1, min(n - 1, i + 2) - max(0, i - 2)) for c in range(3)]
        p.append([round(sum(w * q[c] for w, q in ws) / s + sl[c] * (i - m), 1) for c in range(3)])
    out.append(dict(f0=k[0], p=p))
json.dump(out, open(sys.argv[2], "w")); print(len(out), "people;", "on screen at the end:", sum(t["f0"] + len(t["p"]) >= len(F) for t in out))
