"""Builds img/ from src/img: cut-outs, textures and blank/engraved product pairs.
Run: uv run --with pillow --with numpy --with fonttools --with brotli python src/engrave.py"""
import io
import pathlib

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "src" / "img", ROOT / "img"
CLIENT = pathlib.Path(r"C:\Users\Gebruiker\OneDrive - Q4S\Documenten\Opdrachten\Funnelbricks\Projecten\Fovasto\Afbeeldingen")
S = 1.5  # engraving is drawn on an enlarged photo so letters stay crisp


def ttf(name):
    f = TTFont(ROOT / "fonts" / f"{name}.woff2")
    f.flavor = None
    b = io.BytesIO()
    f.save(b)
    return b.getvalue()


PAN, GEN = ttf("panchang"), ttf("general-sans")


def font(kind, size):
    size = int(size * S)
    if kind == "pan":
        return ImageFont.truetype(io.BytesIO(PAN), size)
    if kind == "gen":
        f = ImageFont.truetype(io.BytesIO(GEN), size)
        f.set_variation_by_axes([600])
        return f
    return ImageFont.truetype("C:/Windows/Fonts/georgiai.ttf", size)


def save(im, name, w=None, q=80):
    if w and im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(OUT / f"{name}.webp", quality=q, method=6)


# ---------------------------------------------------------------- logo (black key -> alpha)
def key_black(im):
    a = np.asarray(im.convert("RGB")).astype(float)
    alpha = np.clip((a.max(2) - 14) / 70, 0, 1)
    rgb = np.clip(a / np.maximum(alpha, .02)[..., None], 0, 255)
    return Image.fromarray(np.dstack([rgb, alpha * 255]).astype("uint8"), "RGBA")


logo = Image.open(CLIENT / "71.png").convert("RGB")
mark = key_black(logo.crop((70, 15, 1040, 1000)))
word = key_black(logo.crop((36, 1025, 1112, 1165)))
MARK = mark.getchannel("A")


# ---------------------------------------------------------------- drawing helpers, all in photo pixels
class Art:
    def __init__(self, size):
        self.m = Image.new("L", size, 0)
        self.d = ImageDraw.Draw(self.m)

    def text(self, t, x, y, size, kind="gen", track=0):
        f = font(kind, size)
        if not track:
            self.d.text((x * S, y * S), t, fill=255, font=f, anchor="mm")
            return
        ws = [f.getlength(c) + track * S for c in t]
        cx = x * S - (sum(ws) - track * S) / 2
        for c, w in zip(t, ws):
            self.d.text((cx, y * S), c, fill=255, font=f, anchor="lm")
            cx += w

    def mark(self, x, y, w):
        w = int(w * S)
        g = MARK.resize((w, round(w * MARK.height / MARK.width)), Image.LANCZOS)
        self.m.paste(255, (int(x * S - g.width / 2), int(y * S - g.height / 2)), g)

    def ring(self, x, y, r, w=2):
        self.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], outline=255, width=max(1, int(w * S)))

    def line(self, x0, y0, x1, y1, w=3):
        self.d.line([x0 * S, y0 * S, x1 * S, y1 * S], fill=255, width=int(w * S))

    def arrow(self, x, y, s, w, ang=0):
        """Arrow with its tip direction in quarter turns: 0 right, 1 up, 2 left."""
        pts = [[(-s, 0), (s, 0)], [(s * .3, -s * .62), (s, 0), (s * .3, s * .62)]]
        rot = {0: lambda a, b: (a, b), 1: lambda a, b: (b, -a), 2: lambda a, b: (-a, b)}[ang]
        for p in pts:
            q = [((x + rot(*c)[0]) * S, (y + rot(*c)[1]) * S) for c in p]
            self.d.line(q, fill=255, width=int(w * S), joint="curve")


rng = np.random.default_rng(7)


def burn(base, mask, mode):
    b = np.asarray(base).astype(float)
    m = np.asarray(mask.filter(ImageFilter.GaussianBlur(.6))).astype(float)[..., None] / 255
    halo = np.asarray(mask.filter(ImageFilter.GaussianBlur(5))).astype(float)[..., None] / 255
    grain = rng.normal(1, .07, b.shape[:2])[..., None]
    grain[::2] *= .95  # raster lines of a real laser pass
    # bevel: light comes from the top left, so the lower right wall of a groove catches it
    hi = np.asarray(ImageChops.subtract(ImageChops.offset(mask, 2, 2), mask)).astype(float)[..., None] / 255
    if mode == "wood":
        out = b * (1 - .16 * halo) * (1 - m) + (b * .1 + [9, 4, 2]) * grain * m
        out += hi * 34
    elif mode == "leather":
        out = b * (1 - .12 * halo) * (1 - m) + (b * .16 + [8, 3, 1]) * grain * m
        out += hi * 40
    elif mode == "steel":
        out = b * (1 - m) + (b * .2 + [6, 9, 14]) * grain * m
        out += hi * 50
    elif mode == "coat":  # laser removes the black coating, bare steel shows
        shade = .62 + .38 * np.clip(b.mean(2, keepdims=True) / 60, 0, 1)
        out = b * (1 - m) + np.array([206, 213, 222]) * shade * grain * m
    else:  # frosted glass
        out = b * (1 - .8 * m) + np.array([226, 238, 252]) * .8 * grain * m + halo * 10
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"))


def photo(name):
    im = Image.open(SRC / f"{name}.png").convert("RGB")
    return im.resize((int(im.width * S), int(im.height * S)), Image.LANCZOS)


def plank(a):
    x, y = 507, 500
    a.ring(x, y, 222, 6), a.ring(x, y, 206, 2.4)
    a.text("FAMILIE", x, y - 100, 32, "gen", 12)
    a.text("Van Dijk", x, y - 8, 96, "geo")
    a.line(x - 70, y + 60, x + 70, y + 60, 3)
    a.text("SAMEN AAN TAFEL", x, y + 98, 23, "gen", 5)


def bord(a):
    a.text("Receptie", 486, 290, 66)
    a.arrow(690, 293, 26, 6)
    a.line(318, 244, 318, 338, 4)


def notitieboek(a):
    a.mark(462, 420, 150)
    a.text("Sophie", 462, 566, 68, "geo")


def glas(a):
    a.text("J & M", 512, 420, 112, "geo")
    a.line(442, 500, 582, 500, 2)
    a.text("PROOST OP ONS", 512, 532, 19, "gen", 4)


def fles(a):
    a.mark(284, 500, 150)
    a.text("FOVASTO", 284, 606, 25, "pan")


def wijnkist(a):
    a.ring(281, 330, 62, 2.4)
    a.text("70", 281, 330, 62, "geo")
    a.text("Proost,", 281, 470, 52, "geo")
    a.text("opa!", 281, 528, 52, "geo")
    a.line(231, 590, 331, 590, 2)
    a.text("VAN ONS ALLEMAAL", 281, 622, 13, "gen", 1.5)


def paneel(a):
    x = 290
    rows = [("Receptie", 0), ("Vergaderzaal", 0), ("Trappenhuis", 1), ("Kantine", 2)]
    a.mark(x, 262, 92)
    a.line(x - 108, 350, x + 108, 350, 2)
    for i, (t, d) in enumerate(rows):
        yy = 410 + i * 78
        f = font("gen", 27)
        a.d.text(((x - 108) * S, yy * S), t, fill=255, font=f, anchor="lm")
        a.arrow(x + 94, yy, 13, 3.6, d)


def onderzetter(a):
    a.ring(512, 512, 262, 3)
    a.mark(512, 470, 210)
    a.text("FOVASTO", 512, 632, 40, "pan")


PAIRS = {"plank": (plank, "wood"), "bord": (bord, "steel"), "notitieboek": (notitieboek, "leather"), "glas": (glas, "glass"),
         "fles": (fles, "coat"), "wijnkist": (wijnkist, "wood"), "paneel": (paneel, "coat"), "onderzetter": (onderzetter, "wood")}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    save(mark, "logo-mark", 256, 90)
    save(word, "logo-woord", 520, 90)
    icon = Image.new("RGBA", (1010, 1010), (5, 7, 11, 255))
    icon.alpha_composite(mark, (20, 12))
    for n in (32, 180, 192, 512):
        icon.resize((n, n), Image.LANCZOS).convert("RGB").save(OUT / f"icon-{n}.png", optimize=True)

    las = Image.open(SRC / "laser.png").convert("RGB")
    flat = las.copy()
    for c in [(0, 0), (575, 0), (0, 1023), (575, 1023)]:
        ImageDraw.floodfill(flat, c, (255, 0, 255), thresh=26)
    f = np.asarray(flat)
    a = Image.fromarray((~((f[..., 0] == 255) & (f[..., 1] == 0) & (f[..., 2] == 255)) * 255).astype("uint8"))
    a = a.filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))
    las.putalpha(a)
    print("laser bbox", a.getbbox())
    save(las, "laser", q=88)

    for t in ("hout", "leer"):
        save(Image.open(SRC / f"t-{t}.png").convert("RGB"), f"t-{t}", q=82)

    for name, (draw, mode) in PAIRS.items():
        base = photo(name)
        art = Art(base.size)
        draw(art)
        x0, y0, x1, y1 = art.m.getbbox()
        # sweep box in %, used by build.py for the laser line
        print(f'    "{name}": ({100 * x0 / base.width:.1f}, {100 * x1 / base.width:.1f}, {100 * y0 / base.height:.1f}, {100 * y1 / base.height:.1f}),')
        done = burn(base, art.m, mode)
        for im, suf in ((base, "-blanco"), (done, "")):
            save(im, name + suf, 1200, 80)
            save(im, name + suf + "-700", 700, 76)

    save(Image.open(SRC / "vonk.png").convert("RGB"), "laser-macro", 1400, 80)
    for cid, name, box in (("124.png", "live-graveren-beurs", None), ("126.png", "geschenkset", None), ("123.png", "naamborden", None),
                           ("33.jpg", "evenement-zaal", None), ("133.png", "live-graveren-stand", (0, 142, 1182, 534)),
                           ("79.jpg", "typeplaatjes", None)):
        im = Image.open(CLIENT / cid).convert("RGB")
        im = im.crop(box) if box else im
        save(im, name, 1448, 80)
        save(im, name + "-700", 700, 76)
