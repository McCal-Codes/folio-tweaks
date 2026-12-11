#!/usr/bin/env python3
"""Draws the banners Folio's Market shows in a carousel (index.json `banners`, Folio 0.7.0 beta 9).

One 960 x 480 picture per package, in the style of a Sileo featured banner: a two-color gradient of the package's own
colors with soft light behind, the package's page picture on an unfolded Fold leaning in from the right, and its icon
top left. The lower left stays calm and dark, because that is where Folio draws the banner's title over a shade.
A package without a page picture gets a stack of leaning pages instead. Re-run after a hero, an icon or a color changes:

    python3 artwork/banners.py

Requires Pillow. The WEBPs are checked in, so a build never needs it. Nothing here moves: a banner is a still picture.
"""
import math
import pathlib

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 960, 480
S = 2  # drawn at twice the size, then scaled down, for smooth edges
repo = pathlib.Path(__file__).resolve().parent.parent
out = repo / "assets" / "banners"
out.mkdir(parents=True, exist_ok=True)

# Each package's two colors (the first is its page tint) and where the interesting part of its picture is, from 0 (left)
# to 1 (right). Packages that share a tint get a different second color, so no two banners in a row look the same.
# A page picture that is already a drawn phone on one flat color is cut out and shown as it is (PHONES), not put on a Fold.
LOOKS = {
    "cabinet": ("#0A84FF", "#64D2FF", .75),
    "colored-albums": ("#FF375F", "#FF9F0A", .5),
    "duet": ("#5E5CE6", "#BF5AF2", .78),
    "effect-tilt": ("#5E5CE6", "#64D2FF", .5),
    "flipbook": ("#30B0C7", "#34C759", .78),
    "harborline": ("#5E5CE6", "#FF6482", .62),
    "palette": ("#FF9F0A", "#FFD60A", .5),
    "roll-call": ("#FF3B30", "#AF52DE", .35),
    "standby-2": ("#FF3B30", "#3A0A0A", .5),
}


PHONES = {"colored-albums", "standby-2"}
# Page pictures that are a single close-up shown whole on the screen, over a blurred copy of themselves, rather than cropped.
WHOLE = {"cabinet"}


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def lerp_image(a, b, mask):
    """[a] where [mask] is black, [b] where it is white."""
    return Image.composite(b, a, mask)


def background(c1, c2):
    """A diagonal gradient: the second color top right, the first in the middle, near black bottom left."""
    w, h = W * S, H * S
    deep = mix(c1, (8, 8, 12), .78)
    # One small gradient scaled up is smooth and fast.
    small = Image.new("RGB", (96, 48))
    px = small.load()
    for y in range(48):
        for x in range(96):
            t = (x / 95) * .62 + (1 - y / 47) * .38  # 0 bottom left .. 1 top right
            px[x, y] = mix(deep, c1, t / .55) if t < .55 else mix(c1, c2, (t - .55) / .45)
    img = small.resize((w, h), Image.BICUBIC)
    # Soft light: a large glow of the second color top right and a smaller one of the first, low in the middle.
    for (cx, cy, r, color, alpha) in ((.82, .05, .55, c2, 150), (.5, .95, .35, c1, 90)):
        glow = Image.new("L", (w, h), 0)
        ImageDraw.Draw(glow).ellipse(
            (cx * w - r * w, cy * h - r * w, cx * w + r * w, cy * h + r * w), fill=alpha)
        glow = glow.filter(ImageFilter.GaussianBlur(r * w * .35))
        img = lerp_image(img, Image.new("RGB", (w, h), mix(color, (255, 255, 255), .15)), glow)
    # Keep the lower left dark and quiet for the title.
    shade = Image.new("L", (w, h), 0)
    ImageDraw.Draw(shade).ellipse((-w * .35, h * .35, w * .55, h * 1.6), fill=120)
    shade = shade.filter(ImageFilter.GaussianBlur(w * .08))
    return lerp_image(img, Image.new("RGB", (w, h), mix(c1, (0, 0, 0), .85)), shade)


def rounded_mask(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=255)
    return mask


def cover(picture, size, focus):
    """Fills [size] with [picture], cropped around [focus] across."""
    sw, sh = size
    scale = max(sw / picture.size[0], sh / picture.size[1])
    pic = picture.resize((math.ceil(picture.size[0] * scale), math.ceil(picture.size[1] * scale)), Image.LANCZOS)
    x = round((pic.size[0] - sw) * focus)
    y = (pic.size[1] - sh) // 2
    return pic.crop((x, y, x + sw, y + sh))


def cut_out(picture):
    """The drawing on a page picture with one flat background color, with that color made see-through."""
    picture = picture.convert("RGB")
    # The outermost pixels of an exported picture are often off-color; leave them out.
    picture = picture.crop((2, 2, picture.size[0] - 2, picture.size[1] - 2))
    bg = picture.getpixel((2, 2))
    diff = ImageChops.difference(picture, Image.new("RGB", picture.size, bg)).convert("L")
    mask = diff.point(lambda v: 255 if v > 40 else 0)
    # Keep only columns the drawing really fills, so a stray line of pixels near the edge is left behind.
    cols = [sum(1 for y in range(0, mask.size[1], 4) if mask.getpixel((x, y))) for x in range(mask.size[0])]
    filled = [x for x, n in enumerate(cols) if n > mask.size[1] // 4 * .2]
    box = (filled[0], 0, filled[-1] + 1, mask.size[1])
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    drawing = picture.convert("RGBA")
    drawing.putalpha(mask)
    return drawing.crop(box)


def whole(picture, size):
    """[picture] shown whole in [size], over a dimmed, blurred copy of itself filling the rest."""
    back = cover(picture, size, .5).filter(ImageFilter.GaussianBlur(18 * S))
    back = Image.blend(back, Image.new("RGB", size, (0, 0, 0)), .25)
    scale = min(size[0] * .92 / picture.size[0], size[1] * .92 / picture.size[1])
    pic = picture.resize((round(picture.size[0] * scale), round(picture.size[1] * scale)), Image.LANCZOS)
    back.paste(pic, ((size[0] - pic.size[0]) // 2, (size[1] - pic.size[1]) // 2), rounded_mask(pic.size, 14 * S))
    return back


def fold(screen):
    """An unfolded Fold: a dark frame around [screen], with the faint line of the hinge down the middle."""
    border, radius = 14 * S, 46 * S
    fw, fh = screen.size[0] + 2 * border, screen.size[1] + 2 * border
    device = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    ImageDraw.Draw(device).rounded_rectangle((0, 0, fw - 1, fh - 1), radius, fill=(18, 18, 22, 255))
    ImageDraw.Draw(device).rounded_rectangle((2 * S, 2 * S, fw - 1 - 2 * S, fh - 1 - 2 * S), radius - 2 * S,
                                             outline=(70, 70, 80, 255), width=S)
    inner = screen.convert("RGBA")
    inner.putalpha(rounded_mask(screen.size, radius - border))
    device.alpha_composite(inner, (border, border))
    hinge = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    ImageDraw.Draw(hinge).rectangle((fw // 2 - S, border, fw // 2 + S, fh - border), fill=(0, 0, 0, 40))
    device.alpha_composite(hinge)
    return device


def drop(canvas, layer, at, blur=22, offset=(0, 18), strength=150):
    """Pastes [layer] at [at] with a soft shadow under it."""
    alpha = layer.split()[-1]
    shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    shadow.putalpha(alpha.point(lambda a: a * strength // 255))
    pad = blur * S * 3
    big = Image.new("RGBA", (layer.size[0] + 2 * pad, layer.size[1] + 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(shadow, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(blur * S))
    _paste_clipped(canvas, big, (at[0] - pad + offset[0] * S, at[1] - pad + offset[1] * S))
    _paste_clipped(canvas, layer, at)


def _paste_clipped(canvas, layer, at):
    """alpha_composite that allows [layer] to run past the canvas edges."""
    x, y = at
    left, top = max(0, -x), max(0, -y)
    right = min(layer.size[0], canvas.size[0] - x)
    bottom = min(layer.size[1], canvas.size[1] - y)
    if right <= left or bottom <= top:
        return
    canvas.alpha_composite(layer.crop((left, top, right, bottom)), (x + left, y + top))


def leaning_pages(c1, c2, icon):
    """For a package with no page picture: three pages leaning back, the icon on the front one."""
    pw, ph = 300 * S, 340 * S
    layer = Image.new("RGBA", (640 * S, 560 * S), (0, 0, 0, 0))
    for i, (dx, angle, shade) in enumerate(((0, 18, .55), (70, 9, .3), (140, 0, 0))):
        page = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        color = mix((255, 255, 255), c1, shade)
        ImageDraw.Draw(page).rounded_rectangle((0, 0, pw - 1, ph - 1), 34 * S, fill=color + (255,))
        if i == 2:
            ic = icon.resize((150 * S, 150 * S), Image.LANCZOS)
            page.alpha_composite(ic, ((pw - ic.size[0]) // 2, (ph - ic.size[1]) // 2))
        page = page.rotate(angle, resample=Image.BICUBIC, expand=True)
        drop(layer, page, (dx * S + 40 * S, 60 * S + (page.size[1] - ph) // -2), blur=16, offset=(0, 12), strength=110)
    return layer


def banner(slug, c1, c2, focus):
    c1, c2 = rgb(c1), rgb(c2)
    canvas = background(c1, c2).convert("RGBA")
    icon = Image.open(repo / "assets" / "icons" / f"{slug}.png").convert("RGBA")
    hero = repo / "assets" / "heroes" / f"{slug}.webp"
    if hero.exists() and slug in PHONES:
        phone = cut_out(Image.open(hero))
        scale = 400 * S / phone.size[1]
        phone = phone.resize((round(phone.size[0] * scale), round(phone.size[1] * scale)), Image.LANCZOS)
        phone = phone.rotate(-8, resample=Image.BICUBIC, expand=True)
        drop(canvas, phone, (W * S - phone.size[0] - 70 * S, 90 * S), blur=24, offset=(-8, 20), strength=160)
    elif hero.exists():
        # The inside screen of an unfolded Fold is wider than tall, which suits these wide pictures.
        picture, size = Image.open(hero).convert("RGB"), (470 * S, 340 * S)
        screen = whole(picture, size) if slug in WHOLE else cover(picture, size, focus)
        device = fold(screen).rotate(-8, resample=Image.BICUBIC, expand=True)
        # Leaning in from the right and running off the bottom edge, as a device does in a Sileo banner.
        drop(canvas, device, (W * S - device.size[0] + 10 * S, 105 * S), blur=26, offset=(-8, 22), strength=170)
    else:
        pages = leaning_pages(c1, c2, icon)
        _paste_clipped(canvas, pages, (W * S - pages.size[0] + 10 * S, 30 * S))
    # The icon, top left, with a soft shadow.
    ic = icon.resize((104 * S, 104 * S), Image.LANCZOS)
    drop(canvas, ic, (44 * S, 40 * S), blur=12, offset=(0, 8), strength=120)
    return canvas.convert("RGB").resize((W, H), Image.LANCZOS)


for slug, (c1, c2, focus) in LOOKS.items():
    if not (repo / "packages" / slug).is_dir():
        continue
    target = out / f"{slug}.webp"
    banner(slug, c1, c2, focus).save(target, "WEBP", quality=84, method=6)
    print(slug, target.stat().st_size)

missing = sorted(p.name for p in (repo / "packages").iterdir() if p.is_dir() and p.name not in LOOKS)
if missing:
    raise SystemExit(f"No banner colors for: {', '.join(missing)}. Add them to LOOKS.")
