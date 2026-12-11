#!/usr/bin/env python3
"""Draws the banners Folio's Market shows in a carousel (index.json `banners`) from real screen captures.

One 1280 x 720 (16:9, Sileo's shape) picture per package, after the featured banners of Sileo repos (Chariz, Havoc) and
the App Store's featured cards: one idea, shown big, from the real thing. The tweak's own screen is a close-up card on
the right (CARD), one or two whole screens standing upright (SCREENS), or the whole picture fading into the package's
color on the left (BLEED). Nothing is drawn to
stand for the tweak: every picture is a crop of a screenshot of Folio, never enlarged, so it stays sharp. The lower left
stays plain, because that is where Folio writes the banner's title, the package's name, over a shade.

It also writes each package's page picture (assets/heroes/), the same banner without the icon, cut to 2:1. The captures live in
artwork/shots/ (taken on the Fold emulator); CARDS says which part of each one is shown. Re-run after a capture, a crop,
an icon or a color changes:

    python3 artwork/banners.py

Requires Pillow. The WEBPs are checked in, so a build never needs it. Nothing here moves: a banner is a still picture.
"""
import pathlib

from PIL import Image, ImageDraw, ImageFilter

W, H = 1280, 720
repo = pathlib.Path(__file__).resolve().parent.parent
shots = repo / "artwork" / "shots"
out = repo / "assets" / "banners"

# Each package's two colors (the first is its page tint). Packages that share a tint get a different second color.
LOOKS = {
    "cabinet": ("#0A84FF", "#64D2FF"),
    "colored-albums": ("#FF375F", "#FF9F0A"),
    "duet": ("#5E5CE6", "#BF5AF2"),
    "effect-tilt": ("#5E5CE6", "#64D2FF"),
    "flipbook": ("#30B0C7", "#34C759"),
    "harborline": ("#5E5CE6", "#FF6482"),
    "palette": ("#FF9F0A", "#FFD60A"),
    "roll-call": ("#FF3B30", "#AF52DE"),
    "standby-2": ("#FF3B30", "#3A0A0A"),
}

# Which capture each banner shows: (mode, file in artwork/shots, (left, top, right, bottom) in its pixels).
# CARD: the part is a close-up card CARD_W wide on the right, so it must be at least CARD_W pixels wide.
# BLEED: the part fills the right BLEED_W of the banner, full height, and fades into the color on its left.
# SCREENS: (mode, [files]) one or two whole screens, upright, running off the bottom edge, as phones do in Sileo banners.
# Either way a crop is only ever made smaller, never larger.
CARDS = {
    "cabinet": ("card", "cabinet-1.webp", (40, 560, 984, 1400)),
    "colored-albums": ("card", "colored-albums-1.webp", (364, 300, 984, 845)),
    "duet": ("card", "duet-1.webp", (0, 880, 984, 1600)),
    "effect-tilt": ("screens", ["effect-tilt-1.webp", "effect-tilt-2.webp"]),
    "flipbook": ("screens", ["flipbook-1.webp", "flipbook-2.webp"]),
    "harborline": ("card", "harborline-2.webp", (364, 420, 984, 1250)),
    "palette": ("card", "roll-call-1.webp", (0, 880, 984, 1760)),
    "roll-call": ("card", "roll-call-2.webp", (0, 600, 984, 1500)),
    "standby-2": ("bleed", "standby-2-2.webp", (0, 0, 1640, 930)),
}

CARD_X, CARD_Y, CARD_W = 600, 48, 620  # the card may run off the bottom edge
BLEED_W = 860
SCREEN_H = 800  # a whole screen, shown this tall; its lower part runs off the banner
SCREEN_RADIUS = 44
RADIUS = 36


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def background(c1, c2):
    """A diagonal gradient, the second color top right to a deep shade of the first bottom left, with one soft glow."""
    deep = mix(c1, (8, 8, 12), .8)
    small = Image.new("RGB", (120, 60))
    px = small.load()
    for y in range(60):
        for x in range(120):
            t = (x / 119) * .6 + (1 - y / 59) * .4  # 0 bottom left .. 1 top right
            px[x, y] = mix(deep, c1, t / .6) if t < .6 else mix(c1, c2, (t - .6) / .4)
    img = small.resize((W, H), Image.BICUBIC)
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W * .55, -H * .6, W * 1.25, H * .7), fill=110)
    glow = glow.filter(ImageFilter.GaussianBlur(W * .1))
    return Image.composite(Image.new("RGB", (W, H), mix(c2, (255, 255, 255), .2)), img, glow)


def smooth_mask(size, radius):
    """A rounded rectangle drawn at four times the size and scaled down, for clean corners."""
    big = Image.new("L", (size[0] * 4, size[1] * 4), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, size[0] * 4 - 1, size[1] * 4 - 1), radius * 4, fill=255)
    return big.resize(size, Image.LANCZOS)


def shadowed(canvas, layer, at, blur=26, offset=(0, 16), strength=140):
    """Pastes [layer] at [at] with a soft shadow, letting it run past the canvas edges."""
    pad = blur * 3
    shadow = Image.new("RGBA", (layer.size[0] + 2 * pad, layer.size[1] + 2 * pad), (0, 0, 0, 0))
    alpha = layer.split()[-1].point(lambda a: a * strength // 255)
    shadow.paste((0, 0, 0, 255), (pad, pad), alpha)
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    for img, (x, y) in ((shadow, (at[0] - pad + offset[0], at[1] - pad + offset[1])), (layer, at)):
        left, top = max(0, -x), max(0, -y)
        right, bottom = min(img.size[0], W - x), min(img.size[1], H - y)
        if right > left and bottom > top:
            canvas.alpha_composite(img.crop((left, top, right, bottom)), (x + left, y + top))


def card(slug):
    _, name, box = CARDS[slug]
    capture = Image.open(shots / name).convert("RGB").crop(box)
    if capture.size[0] < CARD_W:
        raise SystemExit(f"{slug}: the crop is {capture.size[0]} px wide; it needs {CARD_W} so it is never enlarged")
    height = round(capture.size[1] * CARD_W / capture.size[0])
    picture = capture.resize((CARD_W, height), Image.LANCZOS).convert("RGBA")
    # A hairline edge, so a dark capture still reads against a dark corner of the gradient.
    edge = Image.new("RGBA", picture.size, (0, 0, 0, 0))
    ImageDraw.Draw(edge).rounded_rectangle((0, 0, CARD_W - 1, height - 1), RADIUS, outline=(255, 255, 255, 46), width=2)
    picture.alpha_composite(edge)
    picture.putalpha(smooth_mask(picture.size, RADIUS))
    return picture


def bleed(slug, base):
    """The part fills the right of the banner at full height and fades into [base] towards the left."""
    _, name, box = CARDS[slug]
    capture = Image.open(shots / name).convert("RGB").crop(box)
    scale = H / capture.size[1]
    if scale > 1:
        raise SystemExit(f"{slug}: the crop is {capture.size[1]} px tall; it needs {H} so it is never enlarged")
    picture = capture.resize((round(capture.size[0] * scale), H), Image.LANCZOS)
    picture = picture.crop((0, 0, min(picture.size[0], BLEED_W), H))
    fade = Image.new("L", (picture.size[0], 1))
    for x in range(picture.size[0]):
        fade.putpixel((x, 0), min(255, round(255 * x / (picture.size[0] * .45))))
    layer = picture.convert("RGBA")
    layer.putalpha(fade.resize(picture.size))
    base.alpha_composite(layer, (W - picture.size[0], 0))


def screen(name):
    capture = Image.open(shots / name).convert("RGB")
    if capture.size[1] < SCREEN_H:
        raise SystemExit(f"{name}: {capture.size[1]} px tall; it needs {SCREEN_H} so it is never enlarged")
    width = round(capture.size[0] * SCREEN_H / capture.size[1])
    picture = capture.resize((width, SCREEN_H), Image.LANCZOS).convert("RGBA")
    edge = Image.new("RGBA", picture.size, (0, 0, 0, 0))
    ImageDraw.Draw(edge).rounded_rectangle((0, 0, width - 1, SCREEN_H - 1), SCREEN_RADIUS, outline=(255, 255, 255, 60), width=3)
    picture.alpha_composite(edge)
    picture.putalpha(smooth_mask(picture.size, SCREEN_RADIUS))
    return picture


def screens(slug, canvas):
    """One or two whole screens on the right, the second a little lower, as a pair of phones in a Sileo banner."""
    names = CARDS[slug][1]
    pictures = [screen(n) for n in names]
    right = W - 64
    for i, picture in enumerate(reversed(pictures)):
        x = right - picture.size[0] - i * (picture.size[0] + 36)
        y = 64 + (0 if i == len(pictures) - 1 else 56) if len(pictures) > 1 else 56
        shadowed(canvas, picture, (x, y), blur=30, offset=(0, 20), strength=160)


def banner(slug, c1, c2, icon=True):
    canvas = background(rgb(c1), rgb(c2)).convert("RGBA")
    if CARDS[slug][0] == "bleed":
        bleed(slug, canvas)
    elif CARDS[slug][0] == "screens":
        screens(slug, canvas)
    else:
        shadowed(canvas, card(slug), (CARD_X, CARD_Y))
    if icon:
        picture = Image.open(repo / "assets" / "icons" / f"{slug}.png").convert("RGBA").resize((112, 112), Image.LANCZOS)
        shadowed(canvas, picture, (60, 56), blur=12, offset=(0, 8), strength=110)
    return canvas.convert("RGB")


if __name__ == "__main__":
    out.mkdir(parents=True, exist_ok=True)
    for slug, (c1, c2) in LOOKS.items():
        if slug not in CARDS or not (repo / "packages" / slug).is_dir():
            print(slug, "skipped: no capture yet")
            continue
        target = out / f"{slug}.webp"
        banner(slug, c1, c2).save(target, "WEBP", quality=86, method=6)
        # The page's own picture is the same, without the icon (the page shows the icon and name beside it), and 2:1,
        # the shape of the frame a package's page shows it in: the bottom 80 px, where the cards run off, is left out.
        hero = repo / "assets" / "heroes" / f"{slug}.webp"
        banner(slug, c1, c2, icon=False).crop((0, 0, W, W // 2)).save(hero, "WEBP", quality=86, method=6)
        print(slug, target.stat().st_size, hero.stat().st_size)
    missing = sorted(p.name for p in (repo / "packages").iterdir() if p.is_dir() and p.name not in LOOKS)
    if missing:
        raise SystemExit(f"No banner colors for: {', '.join(missing)}. Add them to LOOKS.")
