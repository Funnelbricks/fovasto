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


def save(im, name, big=1400):
    if im.width < 900:  # the client only has ~600px versions of these
        im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 70, 2))
    for w, suf in ((big, ""), (700, "-700")):
        s = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS) if im.width > w else im
        s.save(OUT / f"{name}{suf}.webp", quality=82, method=6)


save(load("79.jpg").crop((40, 500, 2540, 2200)), "typeplaatjes")
for f, name in (("103.png", "wijnkist"), ("105.png", "wijnglazen"), ("92.png", "onderzetters"), ("85.png", "hotelborden"), ("82.png", "veiligheidsborden"),
                ("83.png", "trofeeen"), ("126.png", "geschenkset"), ("123.png", "naamborden"), ("33.jpg", "evenement-zaal")):
    save(load(f), name)
save(ImageEnhance.Color(load("124.png").crop((640, 240, 1448, 846))).enhance(.8), "live-graveren")

# home hero: the client's banner without the ad text that was baked into its dark left side
a = np.asarray(load("109.jpg"))
left = np.zeros(a.shape[:2], np.uint8)
cv2.fillPoly(left, [np.array([(0, 0), (1130, 0), (1130, 396), (810, 396), (810, 565), (660, 565), (660, 800), (0, 800)])], 255)
text = cv2.dilate(((a.max(2) > 62) & (left > 0)).astype(np.uint8) * 255, np.ones((25, 25), np.uint8))
small = cv2.resize(a, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
hole = (cv2.resize(text, small.shape[1::-1], interpolation=cv2.INTER_AREA) > 0).astype(np.uint8)
fill = cv2.GaussianBlur(cv2.inpaint(small, hole, 8, cv2.INPAINT_TELEA), (0, 0), 6)
fill = cv2.resize(fill, a.shape[1::-1], interpolation=cv2.INTER_CUBIC).astype(float)
soft = cv2.GaussianBlur(text.astype(float) / 255, (0, 0), 6)[..., None]
save(Image.fromarray(np.clip(a * (1 - soft) + fill * soft, 0, 255).astype(np.uint8)).crop((690, 0, 2156, 1004)), "hero-fovasto", 1466)
save(load("25.jpg").crop((2700, 1540, 4760, 2960)), "gravure-staal")
# home hero: the photo band of the client's live-engraving flyer, without its header and tagline
band = load("133.png").crop((0, 182, 1182, 534))
save(band.resize((band.width * 2, band.height * 2), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2)), "live-stand", 1900)
