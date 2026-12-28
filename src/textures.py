"""Material scans (ambientCG, CC0) -> img/t-*.webp. Usage: uv run --with pillow python src/textures.py <folder with Metal009.jpg Wood049.jpg Leather037.jpg>"""
import pathlib
import sys

from PIL import Image, ImageEnhance

OUT = pathlib.Path(__file__).resolve().parent.parent / "img"
for src, name, light in (("Metal009", "metaal", 1.32), ("Wood049", "hout", 1.25), ("Leather037", "leer", 1.55)):
    im = Image.open(pathlib.Path(sys.argv[1]) / f"{src}.jpg").convert("RGB").resize((900, 900), Image.LANCZOS)
    ImageEnhance.Brightness(im).enhance(light).save(OUT / f"t-{name}.webp", quality=78, method=6)
