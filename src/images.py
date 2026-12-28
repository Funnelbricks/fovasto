"""Client photos -> img/. Run: uv run --with pillow python src/images.py"""
import pathlib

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


save(load("79.jpg").crop((40, 500, 2540, 2200)), "typeplaatjes")
for f, name in (("103.png", "wijnkist"), ("105.png", "wijnglazen"), ("92.png", "onderzetters"), ("85.png", "hotelborden"), ("82.png", "veiligheidsborden"),
                ("83.png", "trofeeen"), ("126.png", "geschenkset"), ("123.png", "naamborden"), ("33.jpg", "evenement-zaal")):
    save(load(f), name)
save(ImageEnhance.Color(load("124.png").crop((640, 240, 1448, 846))).enhance(.8), "live-graveren")
