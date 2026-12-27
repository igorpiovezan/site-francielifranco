#!/usr/bin/env python3
"""Raster brand images for Francieli Rosa Franco's site: OG card, favicons, icons.
Typographic, same palette as igorpiovezan.com. No photo."""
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
    d = ImageDraw.Draw(image)
    d.rectangle((48, 48, w - 48, h - 48), outline=BRASS, width=3)
    d.text((w / 2, h * 0.27), "FRANCIELI ROSA", font=font(SANS, 34), fill=BRASS, anchor="mm")
    d.text((w / 2, h * 0.45), "FRANCO", font=font(SERIF, 104), fill=CREAM, anchor="mm")
    d.text((w / 2, h * 0.63), "Customer Service  ·  Export & International Trade", font=font(SANS, 32), fill=CREAM, anchor="mm")
    d.text((w / 2, h * 0.73), "Key Account Management  ·  Private Label & US Retail", font=font(SANS, 28), fill=CREAM, anchor="mm")
    d.text((w / 2, h * 0.84), "Portuguese, English & Spanish", font=font(SANS, 26), fill=BRASS, anchor="mm")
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
    icon(180).save(ASSETS / "apple-touch-icon.png", "PNG", optimize=True)
    icon(192).save(ASSETS / "icon-192.png", "PNG", optimize=True)
    icon(512).save(ASSETS / "icon-512.png", "PNG", optimize=True)
    icon(64).save(ASSETS / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    print("assets written")


if __name__ == "__main__":
    main()
