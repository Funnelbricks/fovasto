"""Client photos -> img/. Run: uv run --with pillow --with numpy --with opencv-python-headless python src/images.py"""
import pathlib

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

OUT = pathlib.Path(__file__).resolve().parent.parent / "img"
CLIENT = pathlib.Path(r"C:\Users\Gebruiker\OneDrive - Q4S\Documenten\Opdrachten\Funnelbricks\Projecten\Fovasto\Afbeeldingen")


def load(f):
    a = Image.open(CLIENT / f).convert("RGBA")
    im = Image.new("RGBA", a.size, "white")
    im.alpha_composite(a)
    return im.convert("RGB")


def save(im, name):
    if im.width < 900:  # the client only has ~600px versions of these
        im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 70, 2))
    for w, suf in ((1400, ""), (700, "-700")):
        s = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS) if im.width > w else im
        s.save(OUT / f"{name}{suf}.webp", quality=82, method=6)


# hero pair: the same photo with the engraving removed, so the wipe lines up exactly
plates = load("79.jpg")
a = np.asarray(plates)
area = np.zeros(a.shape[:2], np.uint8)
for poly in ([(150, 420), (405, 420), (405, 750), (150, 750)], [(660, 302), (1185, 368), (1185, 780), (1000, 795), (632, 760), (632, 352), (660, 352)],
             [(365, 868), (972, 918), (972, 1005), (365, 955)]):
    cv2.fillPoly(area, [np.array(poly) * 2], 255)
dark = ((a.mean(2) < 142) & (area > 0)).astype(np.uint8) * 255
mask = cv2.dilate(dark, np.ones((13, 13), np.uint8))
small = cv2.resize(a, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
m4 = (cv2.resize(mask, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_AREA) > 0).astype(np.uint8)
fill = cv2.GaussianBlur(cv2.resize(cv2.inpaint(small, m4, 6, cv2.INPAINT_TELEA), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC), (0, 0), 9).astype(float)
brush = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 38, a.shape[:2]), (0, 0), sigmaX=22, sigmaY=.9)  # brushed grain
soft = cv2.GaussianBlur(mask.astype(float) / 255, (0, 0), 2)[..., None]
blank = Image.fromarray(np.clip(a * (1 - soft) + (fill + brush[..., None]) * soft, 0, 255).astype(np.uint8))
box = (40, 500, 2540, 2200)
save(plates.crop(box), "typeplaatjes")
save(blank.crop(box), "typeplaatjes-blanco")

for f, name in (("103.png", "wijnkist"), ("105.png", "wijnglazen"), ("92.png", "onderzetters"), ("85.png", "hotelborden"), ("82.png", "veiligheidsborden"),
                ("83.png", "trofeeen"), ("126.png", "geschenkset"), ("123.png", "naamborden"), ("33.jpg", "evenement-zaal")):
    save(load(f), name)
save(ImageEnhance.Color(load("124.png").crop((640, 240, 1448, 846))).enhance(.8), "live-graveren")
