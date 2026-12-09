#!/usr/bin/env python3
"""Hide a sparkle whenever somebody nearer is in front of it.
   python3 sparkle-tracks.py <clip folder: tracks.json, heads.json, mask-480x270.raw> <scenes-slop.json> [last close-up frame]"""
import json, sys
D, J = sys.argv[1], sys.argv[2]; close = int(sys.argv[3]) if len(sys.argv) > 3 else 58
m = open(D + "/mask-480x270.raw", "rb").read(); T = json.load(open(D + "/tracks.json")); H = json.load(open(D + "/heads.json")); F = [H[k] for k in sorted(H)]
def on(f, x, y):
    i, j = int(x / 4), int(y / 4); return 0 <= i < 480 and 0 <= j < 270 and m[f * 480 * 270 + j * 480 + i] > 110
out = []
for t in T:
    vis = []
    for r, (x, y, w) in enumerate(t["p"]):
        f = t["f0"] + r; z = min(250, max(36, w * .8)); cy = y - z * .55
        bad = any(b[2] > w * 1.25 and abs(x - b[0]) < b[2] * .5 and b[1] - 4 < cy < b[1] + b[2] * 1.6 for b in F[f])
        if f < close: bad = bad or any(on(f, x + dx * z * .3, cy + dy * z * .4) for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
        vis.append(not bad)
    maj = lambda i: sum(vis[max(0, i - 3):i + 4]) * 2 > len(vis[max(0, i - 3):i + 4])
    v = [all(vis[max(0, i - 1):i + 2]) if t["f0"] + i < close else maj(i) for i in range(len(vis))]; i = 0
    while i < len(v):
        if not v[i]: i += 1; continue
        j = i
        while j < len(v) and v[j]: j += 1
        if j - i >= 6: out.append(dict(f0=t["f0"] + i, p=t["p"][i:j]))
        i = j
d = json.load(open(J)); d["scenes"][0]["tracks"] = out; json.dump(d, open(J, "w")); print(len(out), "sparkles;", sum(t["f0"] + len(t["p"]) >= len(F) for t in out), "at the end")
