#!/usr/bin/env python3
"""Draws the banners Folio's Market shows in a carousel (index.json `banners`) from real screen captures.

One 1280 x 720 (16:9, Sileo's shape) picture per package, after the featured banners of Sileo repos (Chariz, Havoc) and
the App Store's featured cards: the package's icon top left with calm space, and one to three real phones on the right,
upright and running off an edge. Each phone is the Fold's cover phone, its outline built from Samsung's published sizes,
with a real screen capture of the tweak in it. Nothing on a screen is drawn: every capture is a screenshot of Folio, never
enlarged, so it stays sharp. The lower left stays plain, because that is where Folio writes the banner's title, the
package's name, over a shade.

Colors follow color theory: each scene names a scheme (analogous, complementary, split complementary or one hue), and every
accent color is turned from the package's tint on the color wheel, the complement kept to a small accent (60-30-10).
Faint shapes behind the phones hint at what the tweak does. The script measures the white title's contrast where Folio
writes it and stops if it falls under 3:1 on the picture or 4.5:1 with Folio's shade (WCAG 1.4.3).

It also writes each package's page picture (assets/heroes/), the same banner without the icon, cut to 2:1. The captures
live in artwork/shots/ (taken on the Fold emulator); SCENES says what each banner shows and where. Re-run after a
capture, a placement, an icon or a color changes:

    python3 artwork/banners.py

Requires Pillow and NumPy. The WEBPs are checked in, so a build never needs it. Nothing here moves: a banner is a still picture.
"""
import colorsys
import math
import pathlib

import numpy
from PIL import Image, ImageChops, ImageDraw, ImageFilter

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
    # An app of its own: its brand's blue and coral, with the violet that joins them in its banner (artwork/fold-live/).
    "fold-live": ("#3469FE", "#F0746C", "#7348F6"),
    # An app of its own: its icon's own indigo (artwork/shizuku/).
    "shizuku": ("#3F51B5", "#7986CB"),
    # Shizuku+, an app of its own: the same indigo icon, so its banner turns to the violet beside it (artwork/shizuku-plus/).
    "shizuku-plus": ("#3F51B5", "#7E57C2"),
}

# Each banner's scene, so no two look alike: a background style, a color scheme, and what stands on it, back to front.
# ("phone", capture, scale, (cx, cy), angle[, "reflect"]): a capture in the cover phone's outline, centered at (cx, cy);
#     "reflect" stands it on a glossy surface.
# ("piece", capture, (left, top, right, bottom), scale, (cx, cy), angle[, radius]): one real card cut from a capture,
#     floating; radius is the card's own corner radius in the capture (36 if left out), or "pill" for fully round ends.
# ("glow", capture, box): the colors of that part of a capture, blurred into light behind what follows.
# Faint shapes behind the phones hint at what the tweak does; they are never drawn over a capture:
# ("rings", (cx, cy), first radius, step, count, color, alpha), ("arcs", (cx, cy), radii, (from, to), color, alpha),
# ("hexagons", (cx, cy), first radius, step, count, color, alpha), ("grid", (vanishing x, y), color, alpha),
# ("blobs", [(cx, cy, radius, color)], alpha), ("fold", x, color, alpha).
# An app with its own look uses its own: the "brand" background (its three colors, left to right) and ("mark", (cx, cy),
# height, angle), its mark redrawn as shapes (Fold Live's, from artwork/fold-live/).
# ("app", (cx, cy), size) is an app's own icon, from artwork/<name>/, as Android shows it.
# A color is "c1"/"c2" (the package's own), "white", or a name from the scheme (see accents()).
# A scale is never above 1, so nothing is enlarged; an angle is in degrees, counterclockwise. A capture wider than tall is
# the phone on its side (StandBy). Things may run off any edge, as in Chariz's and Havoc's featured banners.
SCENES = {
    # Analogous blues, light: rings from where the panel opens, a long press spreading out.
    "cabinet": ("light", "analogous", [
        ("rings", (500, 330), 70, 64, 6, "deep", 110),
        ("phone", "cabinet-1.webp", .62, (900, 520), 8)]),
    # Analogous warm, near black: the album's own colors as light, sound rings around the player, and both places
    # Afterglow colors: the Now Playing card and, above it, the island with its sound bars in the album's color.
    "colored-albums": ("dark", "analogous", [
        ("glow", "colored-albums-1.webp", (536, 436, 640, 544)),  # the album art
        ("rings", (880, 400), 250, 56, 5, "white", 120),
        ("piece", "colored-albums-1.webp", (511, 411, 897, 798), 1, (900, 430), -5, 60),  # the card, cut on its own edge
        ("piece", "colored-albums-2.webp", (366, 21, 618, 110), 1, (680, 150), 3, "pill")]),
    # Analogous violet: the ground folds at the card's middle, like the phone Duet follows.
    "duet": ("flat", "analogous", [
        ("fold", 890, "a2", 120),
        ("piece", "duet-1.webp", (42, 900, 942, 1594), .76, (890, 340), 0)]),
    # Analogous indigo and cyan, light: a grid running into the distance, for depth.
    "effect-tilt": ("light", "analogous", [
        ("grid", (1560, 300), "deep", 70),
        ("phone", "effect-tilt-1.webp", .32, (740, 470), -12),
        ("phone", "effect-tilt-2.webp", .32, (1010, 400), -12)]),
    # Analogous teal and green: arcs following the fan, a page turning.
    "flipbook": ("gradient", "analogous", [
        ("arcs", (880, 1380), (1180, 1250, 1320, 1390), (228, 312), "white", 110),
        ("phone", "flipbook-3.webp", .34, (690, 480), 9),
        ("phone", "flipbook-2.webp", .34, (1070, 480), -9),
        ("phone", "flipbook-1.webp", .34, (880, 430), 0)]),
    # Split complementary: indigo with a warm pink light, the dock up close.
    "harborline": ("gradient", "split", [
        ("rings", (380, 300), 60, 70, 4, "white", 60),
        ("phone", "harborline-2.webp", .78, (900, 559), 0)]),
    # 60-30-10: amber ground, warm analogous light, and one complementary blue, the color of the cards.
    "palette": ("flat", "complementary", [
        ("blobs", [(560, 110, 170, "a1"), (1220, 120, 150, "c2"), (1180, 690, 210, "k1")], 170),
        ("piece", "roll-call-1.webp", (44, 1504, 940, 1754), .62, (920, 560), 2),
        ("piece", "roll-call-1.webp", (44, 1104, 940, 1474), .62, (850, 350), -2),
        ("piece", "roll-call-1.webp", (44, 900, 940, 1075), .62, (900, 140), 3)]),
    # Analogous red and violet meeting on a slant: rings from the camera, a notification arriving.
    "roll-call": ("split", "analogous", [
        ("rings", (835, 230), 120, 62, 4, "white", 70),
        ("phone", "roll-call-2.webp", .50, (835, 760), 0)]),
    # Fold Live, an app of its own, in its own colors: blue to coral, close to blue's split complement, joined through
    # violet as in its banner, and its mark, three glass panels fanned from a hinge, large, with arcs from the hinge.
    "fold-live": ("brand", "split", [
        ("arcs", (930, 640), (300, 380, 460, 540), (205, 335), "white", 120),
        ("mark", (930, 400), 470, 0)]),
    # Shizuku, an app of its own: one indigo, its icon's, with the icon's hexagon growing out from behind it.
    "shizuku": ("deep", "mono", [
        ("hexagons", (915, 350), 235, 85, 5, "white", 85),
        ("app", (915, 350), 288)]),
    # Shizuku+: indigo into violet on a slant, the hexagons smaller and lower so it can't be taken for Shizuku's.
    "shizuku-plus": ("split", "analogous", [
        ("hexagons", (905, 470), 180, 70, 6, "white", 70),
        ("app", (905, 470), 260)]),
    # One red on near black (monochrome), the phone on its side on a glossy nightstand.
    "standby-2": ("dark", "mono", [("phone", "standby-2-2.webp", .42, (809, 318), 0, "reflect")]),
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


def turn(c, degrees):
    """[c] with its hue turned on the color wheel, keeping its lightness and saturation."""
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in c))
    return tuple(round(v * 255) for v in colorsys.hls_to_rgb((h + degrees / 360) % 1, l, s))


# The colors a scheme adds to the package's own two, all turned from its tint (c1) on the color wheel. A scene may only
# use its own scheme's colors, so its accents stay in harmony with the ground.
SCHEMES = {
    "mono": {},
    "analogous": {"a1": -30, "a2": 30},
    "complementary": {"a1": -30, "a2": 30, "k1": 180},  # mostly analogous, the complement only as the small accent
    "split": {"s1": 150, "s2": 210},
}


def palette(scheme, c1, c2):
    colors = {"c1": c1, "c2": c2, "white": (255, 255, 255), "deep": mix(c1, (8, 8, 12), .45)}
    colors.update({name: turn(c1, d) for name, d in SCHEMES[scheme].items()})
    return colors


def background(style, c1, c2, c3=None):
    """The scene's ground, in the package's two colors (three for a brand gradient)."""
    if style == "brand":  # a brand's own gradient, left to right through its middle color, deepened a little under the title
        return brand_gradient(mix(c1, (8, 8, 12), .2), c3, c2)
    if style == "light":  # pale at the top right, deepening to the tint where the title sits, so white words stay legible
        return gradient(mix(c1, (8, 8, 12), .3), mix(c1, (255, 255, 255), .6), mix(c2, (255, 255, 255), .85), glow=(255, 255, 255))
    if style == "flat":  # one deep color with a soft light behind the right side
        return gradient(mix(c1, (8, 8, 12), .55), mix(c1, (8, 8, 12), .35), glow=mix(c2, (255, 255, 255), .1), strength=70)
    if style == "deep":  # one color, dark at the title and at full strength behind the right side
        return gradient(mix(c1, (8, 8, 12), .5), c1, mix(c2, c1, .5))
    if style == "dark":  # near black, lit by the package's color
        return gradient((10, 10, 14), (14, 12, 18), glow=c1, strength=120)
    if style == "split":  # the two colors meeting on a slanted line
        left, right = gradient(mix(c1, (8, 8, 12), .35), c1), gradient(c2, mix(c2, (255, 255, 255), .15))
        line = Image.new("L", (W, H), 0)
        ImageDraw.Draw(line).polygon(((W * .58, 0), (W, 0), (W, H), (W * .38, H)), fill=255)
        return Image.composite(right, left, line.filter(ImageFilter.GaussianBlur(3)))
    return gradient(mix(c1, (8, 8, 12), .8), c1, c2)


def brand_gradient(left, middle, right, size=(W, H)):
    """Three colors left to right, tilted a little (lower left first), as Fold Live's banner draws its own."""
    small = Image.new("RGB", (120, 60))
    px = small.load()
    for y in range(60):
        for x in range(120):
            t = (x / 119) * .85 + (1 - y / 59) * .15
            px[x, y] = mix(left, middle, t / .5) if t < .5 else mix(middle, right, (t - .5) / .5)
    return small.resize(size, Image.BICUBIC)


def gradient(low, high, top=None, glow=None, strength=110):  # strength 0: no glow
    """A diagonal gradient from [low] bottom left to [high] (then [top]) top right, with one soft glow top right."""
    small = Image.new("RGB", (120, 60))
    px = small.load()
    for y in range(60):
        for x in range(120):
            t = (x / 119) * .6 + (1 - y / 59) * .4  # 0 bottom left .. 1 top right
            if top is None:
                px[x, y] = mix(low, high, t)
            else:
                px[x, y] = mix(low, high, t / .6) if t < .6 else mix(high, top, (t - .6) / .4)
    img = small.resize((W, H), Image.BICUBIC)
    light = glow if glow is not None else (mix(top, (255, 255, 255), .2) if top else None)
    if light is None or strength == 0:
        return img
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse((W * .45, -H * .5, W * 1.15, H * .9), fill=strength)
    mask = mask.filter(ImageFilter.GaussianBlur(W * .1))
    return Image.composite(Image.new("RGB", (W, H), light), img, mask)


def calm():
    """Where accents may show: everywhere but the lower left, where the title goes."""
    mask = Image.new("L", (W, H), 255)
    ImageDraw.Draw(mask).ellipse((-W * .35, H * .45, W * .55, H * 1.5), fill=20)
    return mask.filter(ImageFilter.GaussianBlur(90))


def accent(item, colors):
    """A faint shape behind the phones (see SCENES), drawn at twice the size and scaled down for smooth lines."""
    kind, k = item[0], 2
    big = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    if kind == "rings":
        _, (cx, cy), r0, step, n, color, alpha = item
        for i in range(n):
            r = (r0 + i * step) * k
            d.ellipse((cx * k - r, cy * k - r, cx * k + r, cy * k + r), outline=colors[color] + (round(alpha * (1 - i / n)),), width=3 * k)
    elif kind == "arcs":
        _, (cx, cy), radii, (start, end), color, alpha = item
        for i, r in enumerate(radii):
            r *= k
            d.arc((cx * k - r, cy * k - r, cx * k + r, cy * k + r), start, end, fill=colors[color] + (round(alpha * (1 - i / len(radii))),), width=4 * k)
    elif kind == "hexagons":  # flat top and bottom, like the one in Shizuku's icon
        _, (cx, cy), r0, step, n, color, alpha = item
        for i in range(n):
            r = (r0 + i * step) * k
            corners = [(cx * k + r * math.cos(math.radians(a)), cy * k + r * math.sin(math.radians(a))) for a in range(0, 360, 60)]
            d.line(corners + corners[:2], fill=colors[color] + (round(alpha * (1 - i / n)),), width=3 * k, joint="curve")
    elif kind == "grid":  # one-point perspective: lines run to the vanishing point, uprights close in as they near it
        _, (vx, vy), color, alpha = item
        for y in range(-1400, H + 1500, 150):
            d.line((vx * k, vy * k, -100 * k, y * k), fill=colors[color] + (alpha,), width=2 * k)
        x, gap = -100, 300
        while vx - x > 40 and gap > 6:
            d.line((x * k, 0, x * k, H * k), fill=colors[color] + (alpha,), width=2 * k)
            x, gap = x + gap, gap * .78
    elif kind == "blobs":  # soft pools of light, blurred well past any edge
        _, spots, alpha = item
        for cx, cy, r, color in spots:
            d.ellipse(((cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k), fill=colors[color] + (alpha,))
        big = big.filter(ImageFilter.GaussianBlur(70 * k))
    elif kind == "fold":  # the left half in shade, a lit seam where the two halves meet
        _, x, color, alpha = item
        d.rectangle((0, 0, x * k, H * k), fill=(0, 0, 0, alpha))
        d.line((x * k, 0, x * k, H * k), fill=colors[color] + (min(255, alpha + 60),), width=3 * k)
        big = big.filter(ImageFilter.GaussianBlur(2 * k))
    else:
        raise SystemExit(f"unknown accent {kind}")
    layer = big.resize((W, H), Image.LANCZOS)
    layer.putalpha(ImageChops.multiply(layer.split()[-1], calm()))
    return layer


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
    place(canvas, shadow, (at[0] - pad + offset[0], at[1] - pad + offset[1]))
    place(canvas, layer, at)


def fold_live_mark(height, violet):
    """Fold Live's mark, redrawn from its banner so it stays sharp at any size: three glass panels, the outer two fanned
    24 degrees from a hinge at the bottom, the front one nearly white with a violet dot."""
    k = 4
    w, h = round(height * .58) * k, height * k
    size = (round(w * 2.6), round(h * 1.12))
    pivot = (size[0] / 2, h * 1.02)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    left = round(pivot[0] - w / 2)
    box = (left, round(pivot[1] - h * 1.0), left + w, round(pivot[1] - h * .02))
    radius = w * .36
    edge = max(2, round(w * .035))
    for angle, fill, line in ((24, 105, 175), (-24, 105, 175), (0, 222, 255)):
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle(box, radius, fill=(255, 255, 255, fill), outline=(255, 255, 255, line), width=edge)
        if angle == 0:  # the front panel's dot; the back panels' edges show faintly through its glass
            x0, y0, x1, y1 = box
            dot = w * .3
            cx, cy = (x0 + x1) / 2, y1 - w * .27
            d.ellipse((cx - dot / 2, cy - dot / 2, cx + dot / 2, cy + dot / 2), fill=violet + (255,))
        else:
            layer = layer.rotate(angle, resample=Image.BICUBIC, center=pivot)
        out.alpha_composite(layer)
    return out.resize((size[0] // k, size[1] // k), Image.LANCZOS)


def fold_live_icon(c1, c2, c3, size=192):
    """Fold Live's icon in the shape of Folio's tweak icons (192 px, corner 44, a soft light at the top): its gradient
    and its mark."""
    k = 4
    big = brand_gradient(c1, c3, c2, (size * k, size * k)).convert("RGBA")
    light = Image.new("L", big.size, 0)
    ImageDraw.Draw(light).ellipse((-size * k * .25, -size * k * .65, size * k * 1.25, size * k * .32), fill=80)
    big = Image.composite(Image.new("RGBA", big.size, (255, 255, 255, 255)), big, light.filter(ImageFilter.GaussianBlur(size * k * .08)))
    mark = fold_live_mark(round(size * k * .5), c3)
    big.alpha_composite(mark, ((big.size[0] - mark.size[0]) // 2, round(size * k * .2)))
    big.putalpha(smooth_mask(big.size, 44 * k))
    return big.resize((size, size), Image.LANCZOS)


def app_icon(slug, size=192):
    """An app's own icon from its two layers in artwork/<slug>/, put together the way Android does (the middle two thirds
    of each 432 px layer) in the shape of Folio's tweak icons."""
    layers = [Image.open(repo / "artwork" / slug / f"icon-{n}.png").convert("RGBA") for n in ("background", "foreground")]
    icon = layers[0]
    icon.alpha_composite(layers[1])
    icon = icon.crop((72, 72, 360, 360))
    if size != icon.size[0]:
        icon = icon.resize((size, size), Image.LANCZOS)
    icon.putalpha(smooth_mask(icon.size, round(size * 44 / 192)))
    return icon


def place(canvas, img, at):
    """Pastes [img] at [at], cutting off what runs past the canvas."""
    x, y = at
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
    mask = smooth_mask((sw, sh), max(4, corner - side))
    screen.putalpha(mask)
    # A faint sheen across the glass from the top left corner, as on a real screen under light.
    sheen = Image.new("RGBA", (sw, sh), (255, 255, 255, 0))
    yy, xx = numpy.mgrid[0:sh, 0:sw]
    fade = numpy.clip(34 * (1 - (xx / sw + yy / sh) / .9), 0, 34).astype(numpy.uint8)  # gone by the middle
    sheen.putalpha(ImageChops.multiply(Image.fromarray(fade, "L"), mask))
    screen.alpha_composite(sheen)
    body.alpha_composite(screen, (key + side, end))
    hole = round(HOLE_MM * mm)
    hx, hy = key + side + sw // 2 - hole // 2, end + round(HOLE_TOP_MM * mm) - hole // 2
    lens = Image.new("RGBA", (hole * k, hole * k), (0, 0, 0, 0))
    ImageDraw.Draw(lens).ellipse((0, 0, hole * k - 1, hole * k - 1), fill=(4, 4, 6, 255), outline=(40, 42, 48, 255), width=k)
    body.alpha_composite(lens.resize((hole, hole), Image.LANCZOS), (hx, hy))
    return body.rotate(90, expand=True) if turned else body


def piece(name, box, scale, corner=36):
    """One card cut from a capture, with its own rounded corners (or fully round ends) and a hairline edge."""
    capture = Image.open(shots / name).convert("RGB").crop(box)
    if scale > 1:
        raise SystemExit(f"{name}: scale {scale} would enlarge it; keep it at 1 or below")
    size = (round(capture.size[0] * scale), round(capture.size[1] * scale))
    card = capture.resize(size, Image.LANCZOS).convert("RGBA")
    radius = size[1] // 2 if corner == "pill" else round(corner * scale)
    edge = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(edge).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, outline=(255, 255, 255, 50), width=2)
    card.alpha_composite(edge)
    card.putalpha(smooth_mask(size, radius))
    return card


def scene(slug, canvas, colors):
    for item in SCENES[slug][2]:
        if item[0] == "mark":  # a brand's own mark (only Fold Live's so far)
            _, (cx, cy), height, angle = item
            layer = fold_live_mark(height, colors["c3"])
            shadowed(canvas, layer, (round(cx - layer.size[0] / 2), round(cy - layer.size[1] / 2)), blur=30, offset=(0, 18), strength=90)
            continue
        if item[0] == "app":
            _, (cx, cy), size = item
            shadowed(canvas, app_icon(slug, size), (cx - size // 2, cy - size // 2), blur=30, offset=(0, 18), strength=130)
            continue
        if item[0] in ("rings", "arcs", "hexagons", "grid", "blobs", "fold"):
            canvas.alpha_composite(accent(item, colors))
            continue
        if item[0] == "glow":
            _, name, box = item
            art = Image.open(shots / name).convert("RGB").crop(box).resize((40, 40), Image.BOX)
            light = art.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(60))
            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).ellipse((W * .4, -H * .2, W * 1.05, H * 1.2), fill=235)
            canvas.alpha_composite(_glow(light, mask))
            continue
        if item[0] == "phone":
            _, name, scale, (cx, cy), angle, *extra = item
            layer = phone(name, scale)
        else:
            _, name, box, scale, (cx, cy), angle, *extra = item
            layer = piece(name, box, scale, *extra)
        if angle:
            layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
        at = (round(cx - layer.size[0] / 2), round(cy - layer.size[1] / 2))
        if "reflect" in extra:  # mirrored below, fading out within a third of its height
            mirror = layer.transpose(Image.FLIP_TOP_BOTTOM)
            fade = Image.linear_gradient("L").resize(mirror.size).point(lambda v: max(0, 70 - v * 70 // 85))
            mirror.putalpha(ImageChops.multiply(mirror.split()[-1], fade))
            place(canvas, mirror, (at[0], at[1] + layer.size[1] + 4))
            shadowed(canvas, layer, at, blur=20, offset=(0, 6), strength=120)
            continue
        shadowed(canvas, layer, at, blur=28, offset=(0, 22), strength=170)


def _glow(light, mask):
    layer = light.convert("RGBA")
    layer.putalpha(mask.filter(ImageFilter.GaussianBlur(80)))
    return layer


def banner(slug, c1, c2, c3=None, icon=True):
    style, scheme, _ = SCENES[slug]
    c1, c2, c3 = rgb(c1), rgb(c2), rgb(c3) if c3 else None
    canvas = background(style, c1, c2, c3).convert("RGBA")
    colors = palette(scheme, c1, c2)
    if c3:
        colors["c3"] = c3
    scene(slug, canvas, colors)
    if icon:
        picture = Image.open(repo / "assets" / "icons" / f"{slug}.png").convert("RGBA").resize((112, 112), Image.LANCZOS)
        shadowed(canvas, picture, (60, 56), blur=12, offset=(0, 8), strength=110)
    return canvas.convert("RGB")


def contrast(img, shade):
    """White's contrast with the brightest part (95th percentile) of where Folio writes the title, with or without the
    shade Folio lays under it (clear down to 35% of the height, then to 85% black at the bottom)."""
    px = numpy.asarray(img, dtype=float) / 255
    if shade:
        t = numpy.linspace(0, 1, H)[:, None, None]
        px = px * (1 - numpy.clip((t - .35) / .65, 0, 1) * .85)
    px = px[560:690, 40:480]  # Folio writes the title here: a long name such as Harborline ends near x 470
    lin = numpy.where(px <= .04045, px / 12.92, ((px + .055) / 1.055) ** 2.4)
    lum = numpy.percentile(lin @ [.2126, .7152, .0722], 95)
    return 1.05 / (lum + .05)


if __name__ == "__main__":
    out.mkdir(parents=True, exist_ok=True)
    c1, c2, c3 = (rgb(c) for c in LOOKS["fold-live"])
    fold_live_icon(c1, c2, c3).save(repo / "assets" / "icons" / "fold-live.png")
    app_icon("shizuku").save(repo / "assets" / "icons" / "shizuku.png")
    app_icon("shizuku-plus").save(repo / "assets" / "icons" / "shizuku-plus.png")
    for slug, colors in LOOKS.items():
        if slug not in SCENES or not (repo / "packages" / slug).is_dir():
            print(slug, "skipped: no capture yet")
            continue
        target = out / f"{slug}.webp"
        picture = banner(slug, *colors)
        # The title is large text (WCAG 1.4.3): at least 3:1 on the picture alone, and 4.5:1 with Folio's shade.
        bare, shaded = contrast(picture, False), contrast(picture, True)
        if bare < 3 or shaded < 4.5:
            raise SystemExit(f"{slug}: the title would be hard to read (white is {bare:.1f}:1, {shaded:.1f}:1 shaded)")
        picture.save(target, "WEBP", quality=86, method=6)
        # The page's own picture is the same, without the icon (the page shows the icon and name beside it), and 2:1,
        # the shape of the frame a package's page shows it in: the bottom 80 px, where the phones run off, is left out.
        hero = repo / "assets" / "heroes" / f"{slug}.webp"
        banner(slug, *colors, icon=False).crop((0, 0, W, W // 2)).save(hero, "WEBP", quality=86, method=6)
        print(f"{slug}: {target.stat().st_size} + {hero.stat().st_size} bytes, title {bare:.1f}:1 ({shaded:.1f}:1 shaded)")
    missing = sorted(p.name for p in (repo / "packages").iterdir() if p.is_dir() and p.name not in LOOKS)
    if missing:
        raise SystemExit(f"No banner colors for: {', '.join(missing)}. Add them to LOOKS.")
