#!/usr/bin/env python3
"""Builds an unsigned copy of this source with stand-in package ids, to try on Folio Dev before anything is published.

    python3 tools/dry-run.py <folder outside this repository>
    python3 tools/dry-run.py <same folder> --stage proof/beta8/stage1       the same, with those versions laid over

Folio refuses a local source that uses a built-in package's id, so every `com.mccal.folio.` id becomes `dev.dryrun.`.
The packages are otherwise what would be published. Nothing here is signed or uploaded.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REAL, STAND_IN = "com.mccal.folio.", "dev.dryrun."
PORT = 8787  # the address Folio Dev's "Add a local source" uses
MARKER = ".folio-dry-run"  # marks a folder whose source/ this tool may replace


def rewrite(path: pathlib.Path, change) -> None:
    value = json.loads(path.read_text(encoding="utf-8"))
    change(value)
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def stand_in(package_id: str) -> str:
    return STAND_IN + package_id[len(REAL):] if package_id.startswith(REAL) else package_id


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a stand-in copy of this source for Folio Dev.")
    parser.add_argument("out", type=pathlib.Path, help="a folder outside this repository")
    parser.add_argument("--stage", action="append", default=[], type=pathlib.Path,
                        help="a folder of package folders to lay over packages/, in order")
    args = parser.parse_args()
    out = args.out.resolve()
    if out == ROOT or ROOT in out.parents:
        print("choose a folder outside this repository")
        return 1
    copy, marker = out / "source", out / MARKER
    if copy.exists():
        if not marker.is_file():
            print(f"{copy} exists and this tool did not make it: choose another folder")
            return 1
        shutil.rmtree(copy)
    out.mkdir(parents=True, exist_ok=True)
    marker.write_bytes(b"made by tools/dry-run.py\n")
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "_site", "proof", "__pycache__", "*.pem"))
    for stage in args.stage:
        if not stage.is_dir():
            print(f"{stage} is not a folder")
            return 1
        shutil.copytree(stage, copy / "packages", dirs_exist_ok=True)

    for manifest in (copy / "packages").glob("*/manifest.json"):
        rewrite(manifest, lambda m: m.update(id=stand_in(m["id"])))

    def source(value):
        value["name"] = "Dry run, " + value["name"]
        for item in value.get("featured", []):
            item["package"] = stand_in(item["package"])
        for item in value.get("banners", {}).get("items", []):
            if "package" in item:
                item["package"] = stand_in(item["package"])

    rewrite(copy / "source.json", source)
    built = subprocess.run([sys.executable, str(copy / "tools" / "build.py"), "--no-sign"],
                           env={**os.environ, "PYTHONUTF8": "1"})
    if built.returncode != 0:
        return built.returncode
    for entry in json.loads((copy / "_site" / "index.json").read_text(encoding="utf-8"))["packages"]:
        print(f"    {entry['id']} {entry['version']}")
    print("\nServe it, and point the phone at this computer (add -s <serial> if more than one phone is attached):\n")
    print(f'    python -m http.server {PORT} --bind 127.0.0.1 --directory "{copy / "_site"}"')
    print(f"    adb reverse tcp:{PORT} tcp:{PORT}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
