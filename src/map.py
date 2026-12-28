"""src/osm.json (Overpass, OpenStreetMap ODbL) -> img/kaart.svg: the streets around Fovasto as engraved lines."""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
LAT, LON, W, H = 51.9630979, 4.5861864, 1600, 1000  # pin sits exactly in the centre
MPP = 1.02  # metres per svg unit
KX, KY = 111320 * math.cos(math.radians(LAT)) / MPP, 110574 / MPP
STYLE = {"water": (1.2, .28), "building": (1, .42), "service": (1.2, .4), "cycleway": (1, .3), "rail": (2.4, .7),
         "straat": (2.6, .75), "hoofd": (5, 1)}
MAIN = {"motorway", "motorway_link", "trunk", "primary", "secondary"}


def kind(t):
    h = t.get("highway")
    if h:
        return "hoofd" if h in MAIN else h if h in STYLE else "straat"
    return "rail" if "railway" in t else "building" if "building" in t else "water"


groups = {k: [] for k in STYLE}
for e in json.loads((ROOT / "src" / "osm.json").read_text(encoding="utf-8"))["elements"]:
    pts = [(round(W / 2 + (p["lon"] - LON) * KX), round(H / 2 - (p["lat"] - LAT) * KY)) for p in e.get("geometry", []) if p]
    if not any(-40 < x < W + 40 and -40 < y < H + 40 for x, y in pts):
        continue
    out = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, out[-1]) >= 3 or p == pts[-1]:
            out.append(p)
    groups[kind(e.get("tags", {}))].append("M" + "L".join(f"{x} {y}" for x, y in out))
g = "".join(f'<path d="{"".join(d)}" stroke-width="{STYLE[k][0]}" opacity="{STYLE[k][1]}"/>' for k, d in groups.items() if d)
svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none" stroke="#c9d3df" stroke-linecap="round" stroke-linejoin="round">{g}</svg>'
(ROOT / "img" / "kaart.svg").write_text(svg, encoding="utf-8", newline="\n")
print(len(svg) // 1024, "KB")
