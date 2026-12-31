#!/usr/bin/env python3
"""Raster brand images for Francieli Rosa Franco's site: OG card, favicons, icons.
Portrait and text in Francieli Rosa Franco's rosé palette."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
INK = (244, 213, 222)
CREAM = (59, 29, 40)
BRASS = (134, 54, 80)


def font(path, size):
    return ImageFont.truetype(path, size)


def og():
    w, h = 1200, 630
    scale = 2
    size = (w * scale, h * scale)
    cx, cy = 938, 315
    image = Image.new("RGB", size, INK)
    d = ImageDraw.Draw(image)

    def scaled(box):
        return tuple(round(v * scale) for v in box)

    # Overlapping rose petals and soft circles behind the portrait.
    for n in range(8):
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        fill = (249, 226, 232, 255) if n % 2 else (232, 175, 190, 255)
        ld.ellipse(scaled((cx - 78, cy - 275, cx + 78, cy + 10)),
                   fill=fill, outline=(168, 93, 115, 255), width=2 * scale)
        layer = layer.rotate(-n * 45, resample=Image.BICUBIC, center=(cx * scale, cy * scale))
        image.paste(layer, (0, 0), layer)

    d.ellipse(scaled((cx - 292, cy - 292, cx + 292, cy + 292)), outline=(168, 93, 115), width=scale)
    image = image.resize((w, h), Image.LANCZOS)
    pw, ph = 360, 480
    px, py = cx - pw // 2, (h - ph) // 2
    with Image.open(ASSETS / "photos" / "francieli-rosa-franco.jpg") as src:
        photo = src.convert("RGB").resize((pw, ph), Image.LANCZOS)
    mask = Image.new("L", (pw * scale, ph * scale), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((0, 0, pw * scale - 1, pw * scale - 1), fill=255)
    md.rectangle((0, pw * scale // 2, pw * scale - 1, ph * scale - 1), fill=255)
    mask = mask.resize((pw, ph), Image.LANCZOS)
    image.paste(photo, (px, py), mask)
    d = ImageDraw.Draw(image)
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
    image = Image.new("RGB", (size, size), (253, 244, 246))  # #fdf4f6
    d = ImageDraw.Draw(image)
    m = int(size * 0.08)
    d.rounded_rectangle((m, m, size - m, size - m), radius=int(size * 0.12), outline=(142, 59, 85), width=max(2, size // 32))
    d.text((size / 2, size * 0.55), "FF", font=font(SERIF, int(size * 0.30)), fill=(142, 59, 85), anchor="mm")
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
