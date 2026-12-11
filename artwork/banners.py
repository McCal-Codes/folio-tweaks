#!/usr/bin/env python3
"""Draws the banners Folio's Market shows in a carousel (index.json `banners`, Folio 0.7.0 beta 9).

One 960 x 480 picture per package: its page picture (assets/heroes) on a shade of the page's own tint, with room at the
bottom for the title Folio draws over it. A package without a page picture gets its icon instead. Re-run after a hero
or a tint changes:

    python3 artwork/banners.py

Requires Pillow. The WEBPs are checked in, so a build never needs it.
"""
import json
import pathlib

from PIL import Image, ImageDraw, ImageFilter

W, H = 960, 480
BOX_W, BOX_H, TOP = 880, 330, 34
RADIUS = 22

repo = pathlib.Path(__file__).resolve().parent.parent
out = repo / "assets" / "banners"
out.mkdir(parents=True, exist_ok=True)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def background(tint):
    top = mix(tint, (0, 0, 0), .25)
    bottom = mix(tint, (0, 0, 0), .72)
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        for x in range(W):
            # A diagonal fade: lighter top left, deeper bottom right.
            t = min(1.0, max(0.0, (y / H) * .7 + (x / W) * .3))
            px[x, y] = mix(top, bottom, t)
    return img


def rounded(img, radius):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.size[0] - 1, img.size[1] - 1), radius, fill=255)
    return mask


def place(canvas, picture, radius):
    # A soft shadow under the picture, then the picture with rounded corners.
    x = (W - picture.size[0]) // 2
    shadow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shadow).rounded_rectangle((x, TOP + 8, x + picture.size[0], TOP + 8 + picture.size[1]), radius, fill=110)
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    canvas.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), shadow)
    canvas.paste(picture, (x, TOP), rounded(picture, radius))


for pkg in sorted((repo / "packages").iterdir()):
    depiction = json.loads((pkg / "depiction.json").read_text(encoding="utf-8"))
    tint = hex_rgb(depiction.get("tint", "#5E5CE6"))
    slug = pkg.name
    canvas = background(tint)
    hero = repo / "assets" / "heroes" / f"{slug}.webp"
    if hero.exists():
        picture = Image.open(hero).convert("RGB")
        scale = min(BOX_W / picture.size[0], BOX_H / picture.size[1])
        picture = picture.resize((round(picture.size[0] * scale), round(picture.size[1] * scale)), Image.LANCZOS)
        place(canvas, picture, RADIUS)
    else:
        icon = Image.open(repo / "assets" / "icons" / f"{slug}.png").convert("RGBA")
        icon = icon.resize((220, 220), Image.LANCZOS)
        x, y = (W - 220) // 2, TOP + (BOX_H - 220) // 2
        shadow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(shadow).rounded_rectangle((x, y + 8, x + 220, y + 228), 48, fill=110)
        canvas.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), shadow.filter(ImageFilter.GaussianBlur(14)))
        canvas.paste(icon, (x, y), icon)
    target = out / f"{slug}.webp"
    canvas.save(target, "WEBP", quality=82, method=6)
    print(slug, target.stat().st_size)
