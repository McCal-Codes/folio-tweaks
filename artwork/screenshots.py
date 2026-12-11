#!/usr/bin/env python3
"""Makes the package-page screenshots (assets/screenshots/*.webp) from the real captures in artwork/shots/.

Folio shows a screenshot 260 dp tall, which is about 780 pixels on a Fold, so each one is made 780 pixels tall from a
larger capture: always made smaller, never enlarged. SHOTS lists, per package, the captures and the part of each to show.
Re-run after a capture or a crop changes. A file a published page already names is replaced in place; a new one is
listed in the package's depiction.json `screenshots` block with the package's next version (the page is in the package):

    python3 artwork/screenshots.py

Requires Pillow. The WEBPs are checked in, so a build never needs it.
"""
import pathlib

from PIL import Image

HEIGHT = 780
repo = pathlib.Path(__file__).resolve().parent.parent
shots = repo / "artwork" / "shots"
out = repo / "assets" / "screenshots"

# slug -> [(capture in artwork/shots, (left, top, right, bottom) or None for the whole capture, output name)]
SHOTS = {
    # Written over the names the published pages already use, so the pages change without a new package version.
    "cabinet": [("cabinet-1.webp", (0, 400, 984, 1600), "cabinet-panel.webp")],
    "colored-albums": [("colored-albums-1.webp", (0, 150, 984, 1350), "colored-albums-1.webp")],
    "duet": [("duet-1.webp", None, "duet-1.webp"), ("duet-2.webp", None, "duet-2.webp")],
    "effect-tilt": [("effect-tilt-1.webp", None, "effect-tilt-1.webp"), ("effect-tilt-2.webp", None, "effect-tilt-2.webp")],
    "flipbook": [("flipbook-1.webp", None, "flipbook-swipe.webp"), ("flipbook-3.webp", None, "flipbook-3.webp")],
    "harborline": [("harborline-2.webp", (300, 200, 984, 1400), "harborline-dock.webp")],
    # The rest are ready for each package's next version, whose page can then list them.
    "palette": [("roll-call-1.webp", (0, 600, 984, 1900), "palette-1.webp")],
    "roll-call": [("roll-call-1.webp", (0, 250, 984, 1750), "roll-call-1.webp"), ("roll-call-2.webp", (0, 250, 984, 1750), "roll-call-2.webp")],
    "standby-2": [("standby-2-2.webp", None, "standby-2-1.webp"), ("standby-2-1.webp", None, "standby-2-2.webp")],
}


def make(name, box, target):
    capture = Image.open(shots / name).convert("RGB")
    if box:
        capture = capture.crop(box)
    if capture.size[1] < HEIGHT:
        raise SystemExit(f"{name}: {capture.size[1]} px tall; it needs {HEIGHT} so it is never enlarged")
    width = round(capture.size[0] * HEIGHT / capture.size[1])
    capture.resize((width, HEIGHT), Image.LANCZOS).save(target, "WEBP", quality=88, method=6)
    return width


if __name__ == "__main__":
    out.mkdir(parents=True, exist_ok=True)
    for slug, items in SHOTS.items():
        for name, box, target in items:
            path = out / target
            width = make(name, box, path)
            print(f"{slug}: {target} {width}x{HEIGHT} {path.stat().st_size // 1024} KB")
