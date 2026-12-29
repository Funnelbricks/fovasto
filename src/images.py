"""Client photos -> img/. Run: uv run --with pillow --with numpy --with opencv-python-headless python src/images.py
Small client photos are first upscaled 4x with Real-ESRGAN (x4plus) into Afbeeldingen/x4/ (see X4 below)."""
import pathlib
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

OUT = pathlib.Path(__file__).resolve().parent.parent / "img"
CLIENT = pathlib.Path(r"C:\Users\Gebruiker\OneDrive - Q4S\Documenten\Opdrachten\Funnelbricks\Projecten\Fovasto\Afbeeldingen")
X4 = CLIENT / "x4"
ESRGAN = pathlib.Path.home() / "AppData/Local/hermes/tools/realesrgan/realesrgan-ncnn-vulkan.exe"


def flat(a):
    a = a.convert("RGBA")
    im = Image.new("RGBA", a.size, "white")
    im.alpha_composite(a)
    return im.convert("RGB")


def load(f, crop=None):
    """Client photo, optionally cropped; anything under 1500px wide comes from its Real-ESRGAN 4x copy."""
    im = flat(Image.open(CLIENT / f))
    if crop:
        im = im.crop(crop)
    if im.width >= 1500:
        return im
    key = pathlib.Path(f).stem + ("-" + "-".join(map(str, crop)) if crop else "")
    up = X4 / f"{key}.jpg"
    if not up.exists():
        X4.mkdir(exist_ok=True)
        tmp = X4 / f"{key}-in.png"
        im.save(tmp)
        subprocess.run([str(ESRGAN), "-i", str(tmp), "-o", str(X4 / f"{key}.png"), "-n", "realesrgan-x4plus"], check=True, cwd=ESRGAN.parent, capture_output=True)
        flat(Image.open(X4 / f"{key}.png")).save(up, quality=94)
        tmp.unlink()
        (X4 / f"{key}.png").unlink()
    return Image.open(up).convert("RGB")


def grade(im, color=1.04):
    """One look for every photo: clipped levels, a touch of contrast and colour, crisp detail."""
    im = ImageOps.autocontrast(im, cutoff=(0.2, 0.4))
    im = ImageEnhance.Contrast(im).enhance(1.05)
    im = ImageEnhance.Color(im).enhance(color)
    return im


def save(im, name, big=1800):
    for w, suf in ((big, ""), (700, "-700")):
        s = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS) if im.width > w else im
        s.filter(ImageFilter.UnsharpMask(1.0, 45, 2)).save(OUT / f"{name}{suf}.webp", quality=82, method=6)


save(grade(load("79.jpg").crop((40, 500, 2540, 2200))), "typeplaatjes")
for f, name in (("103.png", "wijnkist"), ("105.png", "wijnglazen"), ("92.png", "onderzetters"), ("85.png", "hotelborden"), ("82.png", "veiligheidsborden"),
                ("83.png", "trofeeen"), ("126.png", "geschenkset"), ("123.png", "naamborden"), ("33.jpg", "evenement-zaal")):
    save(grade(load(f)), name)
save(grade(load("124.png", (640, 240, 1448, 846)), .85), "live-graveren")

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
save(grade(load("25.jpg").crop((2700, 1540, 4760, 2960))), "gravure-staal")
# home hero: the photo band of the client's live-engraving flyer, without its header and tagline
save(grade(load("133.png", (0, 182, 1182, 534))), "live-stand", 2400)
# event photos: Unsplash stock (sources in Afbeeldingen/stock/BRONNEN.md), graded like the client's own
for f in sorted((CLIENT / "stock").glob("ev-*.jpg")):
    save(grade(Image.open(f).convert("RGB")), f.stem)
