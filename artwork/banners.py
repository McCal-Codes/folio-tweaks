#!/usr/bin/env python3
"""Draws the banners Folio's Market shows in a carousel (index.json `banners`) from real screen captures.

One 1280 x 720 (16:9, Sileo's shape) picture per package, after the featured banners of Sileo repos (Chariz, Havoc) and
the App Store's featured cards: the package's icon top left with calm space, and one to three real phones on the right,
upright and running off an edge. Each phone is the Fold's cover phone, its outline built from Samsung's published sizes,
with a real screen capture of the tweak in it. Nothing on a screen is drawn: every capture is a screenshot of Folio, never
enlarged, so it stays sharp. The lower left stays plain, because that is where Folio writes the banner's title, the
package's name, over a shade.

It also writes each package's page picture (assets/heroes/), the same banner without the icon, cut to 2:1. The captures
live in artwork/shots/ (taken on the Fold emulator); PHONES says which ones each banner shows and where. Re-run after a
capture, a placement, an icon or a color changes:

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

# The phones each banner shows: (capture in artwork/shots, scale, x, y), drawn back to front. A capture is a whole
# screen of the Fold's cover phone, shown in that phone's outline at [scale] (never above 1, so nothing is enlarged)
# with the outline's top left at (x, y); a phone may run off any edge, as in Chariz's and Havoc's featured banners.
# A capture wider than tall is the phone on its side (StandBy).
PHONES = {
    "cabinet": [("cabinet-1.webp", .42, 760, 70)],
    "colored-albums": [("colored-albums-2.webp", .36, 560, 150), ("colored-albums-1.webp", .42, 770, 40)],
    "duet": [("duet-1.webp", .44, 740, -210)],
    "effect-tilt": [("effect-tilt-1.webp", .34, 580, 150), ("effect-tilt-2.webp", .40, 790, 50)],
    "flipbook": [("flipbook-3.webp", .32, 500, 190), ("flipbook-2.webp", .32, 890, 190), ("flipbook-1.webp", .38, 660, 60)],
    "harborline": [("harborline-2.webp", .56, 610, -140)],
    "palette": [("roll-call-1.webp", .44, 740, -250)],
    "roll-call": [("roll-call-1.webp", .36, 560, 110), ("roll-call-2.webp", .42, 770, -80)],
    "standby-2": [("standby-2-2.webp", .40, 350, 100)],
}

# The Galaxy Z Fold7's cover phone, from Samsung's published sizes: 158.4 x 72.8 mm folded around a 6.5 inch 21:9
# screen (about 151.7 x 65.0 mm). That leaves 3.9 mm of bezel and frame on each side and 3.35 mm above and below;
# the corner radius, camera hole and keys are measured from photos of the phone. All are in millimeters, and scaled
# from the screen's width, so the outline fits the emulator's captures (a little taller than 21:9) without stretching.
SCREEN_MM = 65.0
SIDE_MM, END_MM, FRAME_MM = 3.9, 3.35, 1.1
CORNER_MM = 8.0
HOLE_MM, HOLE_TOP_MM = 3.4, 3.6
KEYS_MM = ((0.24, 0.36), (0.42, 0.52))  # volume and power, as fractions of the body's height, on the right side
KEY_MM = 0.6  # how far a key stands out from the frame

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


def phone(name, scale):
    """A capture inside the cover phone's outline: metal frame, black bezel, rounded screen, camera hole and keys."""
    capture = Image.open(shots / name).convert("RGB")
    if scale > 1:
        raise SystemExit(f"{name}: scale {scale} would enlarge it; keep it at 1 or below")
    turned = capture.size[0] > capture.size[1]
    if turned:  # drawn upright, then turned a quarter so the camera is on the left and the keys on top
        capture = capture.rotate(-90, expand=True)
    sw, sh = round(capture.size[0] * scale), round(capture.size[1] * scale)
    mm = sw / SCREEN_MM
    side, end, frame, key = round(SIDE_MM * mm), round(END_MM * mm), max(2, round(FRAME_MM * mm)), max(2, round(KEY_MM * mm))
    bw, bh = sw + 2 * side, sh + 2 * end
    corner = CORNER_MM * mm
    k = 4  # drawn at four times the size and scaled down, for clean edges
    big = Image.new("RGBA", ((bw + 2 * key) * k, bh * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    ox = key * k
    for top, bottom in KEYS_MM:
        d.rounded_rectangle((ox + (bw - frame) * k, top * bh * k, ox + (bw + key) * k, bottom * bh * k), key * k, fill=(92, 96, 104, 255))
    d.rounded_rectangle((ox, 0, ox + bw * k - 1, bh * k - 1), corner * k, fill=(120, 124, 132, 255))
    d.rounded_rectangle((ox + k, k, ox + bw * k - 1 - k, bh * k - 1 - k), corner * k, outline=(196, 200, 208, 255), width=k)
    d.rounded_rectangle((ox + frame * k, frame * k, ox + (bw - frame) * k - 1, (bh - frame) * k - 1), (corner - frame) * k, fill=(6, 6, 8, 255))
    body = big.resize((bw + 2 * key, bh), Image.LANCZOS)
    screen = capture.resize((sw, sh), Image.LANCZOS).convert("RGBA")
    screen.putalpha(smooth_mask((sw, sh), max(4, corner - side)))
    body.alpha_composite(screen, (key + side, end))
    hole = round(HOLE_MM * mm)
    hx, hy = key + side + sw // 2 - hole // 2, end + round(HOLE_TOP_MM * mm) - hole // 2
    lens = Image.new("RGBA", (hole * k, hole * k), (0, 0, 0, 0))
    ImageDraw.Draw(lens).ellipse((0, 0, hole * k - 1, hole * k - 1), fill=(4, 4, 6, 255), outline=(40, 42, 48, 255), width=k)
    body.alpha_composite(lens.resize((hole, hole), Image.LANCZOS), (hx, hy))
    return body.rotate(90, expand=True) if turned else body


def phones(slug, canvas):
    for name, scale, x, y in PHONES[slug]:
        shadowed(canvas, phone(name, scale), (x, y), blur=28, offset=(0, 22), strength=170)


def banner(slug, c1, c2, icon=True):
    canvas = background(rgb(c1), rgb(c2)).convert("RGBA")
    phones(slug, canvas)
    if icon:
        picture = Image.open(repo / "assets" / "icons" / f"{slug}.png").convert("RGBA").resize((112, 112), Image.LANCZOS)
        shadowed(canvas, picture, (60, 56), blur=12, offset=(0, 8), strength=110)
    return canvas.convert("RGB")


if __name__ == "__main__":
    out.mkdir(parents=True, exist_ok=True)
    for slug, (c1, c2) in LOOKS.items():
        if slug not in PHONES or not (repo / "packages" / slug).is_dir():
            print(slug, "skipped: no capture yet")
            continue
        target = out / f"{slug}.webp"
        banner(slug, c1, c2).save(target, "WEBP", quality=86, method=6)
        # The page's own picture is the same, without the icon (the page shows the icon and name beside it), and 2:1,
        # the shape of the frame a package's page shows it in: the bottom 80 px, where the phones run off, is left out.
        hero = repo / "assets" / "heroes" / f"{slug}.webp"
        banner(slug, c1, c2, icon=False).crop((0, 0, W, W // 2)).save(hero, "WEBP", quality=86, method=6)
        print(slug, target.stat().st_size, hero.stat().st_size)
    missing = sorted(p.name for p in (repo / "packages").iterdir() if p.is_dir() and p.name not in LOOKS)
    if missing:
        raise SystemExit(f"No banner colors for: {', '.join(missing)}. Add them to LOOKS.")
