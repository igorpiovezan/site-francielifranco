#!/usr/bin/env python3
"""Raster brand images for Francieli Rosa Franco's site: OG card, favicons, icons.
Portrait and text, same palette as igorpiovezan.com."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
INK = (16, 33, 30)
CREAM = (246, 241, 231)
BRASS = (226, 181, 106)


def font(path, size):
    return ImageFont.truetype(path, size)


def og():
    w, h = 1200, 630
    image = Image.new("RGB", (w, h), INK)
    with Image.open(ASSETS / "photos" / "francieli-rosa-franco.jpg") as src:
        photo = src.convert("RGB").resize((360, 480), Image.LANCZOS)
    image.paste(photo, (758, 75))
    d = ImageDraw.Draw(image)
    d.rectangle((48, 48, w - 48, h - 48), outline=BRASS, width=3)
    d.rectangle((757, 74, 1118, 555), outline=BRASS, width=2)
    lines = [
        (180, "FRANCIELI ROSA", SANS, 34, BRASS),
        (255, "FRANCO", SERIF, 100, CREAM),
        (345, "Customer Service", SANS, 30, CREAM),
        (390, "Export & International Trade", SANS, 30, CREAM),
        (440, "Key Account Management", SANS, 28, CREAM),
        (480, "Private Label & US Retail", SANS, 28, CREAM),
        (535, "Portuguese, English & Spanish", SANS, 26, BRASS),
    ]
    for y, text, path, size, fill in lines:
        f = font(path, size)
        while d.textlength(text, font=f) > 620:
            size -= 1
            f = font(path, size)
        d.text((90, y), text, font=f, fill=fill, anchor="lm")
    return image


def icon(size):
    image = Image.new("RGB", (size, size), INK)
    d = ImageDraw.Draw(image)
    m = int(size * 0.08)
    d.rounded_rectangle((m, m, size - m, size - m), radius=int(size * 0.12), outline=BRASS, width=max(2, size // 32))
    d.text((size / 2, size * 0.55), "FRF", font=font(SERIF, int(size * 0.30)), fill=CREAM, anchor="mm")
    return image


def main():
    ASSETS.mkdir(exist_ok=True)
    og().save(ASSETS / "og.png", "PNG", optimize=True)
    with Image.open(ASSETS / "photos" / "francieli-rosa-franco.jpg") as src:
        src.convert("RGB").save(ASSETS / "photos" / "francieli-rosa-franco.webp", "WEBP", quality=86, method=6)
    icon(180).save(ASSETS / "apple-touch-icon.png", "PNG", optimize=True)
    icon(192).save(ASSETS / "icon-192.png", "PNG", optimize=True)
    icon(512).save(ASSETS / "icon-512.png", "PNG", optimize=True)
    icon(64).save(ASSETS / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    print("assets written")


if __name__ == "__main__":
    main()
