#!/usr/bin/env python3
"""Checks, before a merge publishes, that the packages move forward from what `main` has published.

    python3 tools/check-release.py                  compares the working tree with origin/main (run `git fetch` first)
    python3 tools/check-release.py --base <ref>

It refuses a package whose files changed without a higher version, a lower version, a lowered minFolio, a package that
disappeared, and a revocation list that lost an entry or changed without a newer timestamp. It prints each changed
package's versions and minFolio so a person can check that minFolio is the Folio that has what the package says. It
does not replace `tools/build.py --no-sign`, which validates the files.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
VERSION = re.compile(r"\d+(\.\d+){0,3}\Z")


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)


def at(base: str, path: str) -> dict | None:
    done = git("show", f"{base}:{path}")
    return json.loads(done.stdout.decode("utf-8")) if done.returncode == 0 else None


def number(version: str) -> tuple[int, ...] | None:
    if not VERSION.match(version or ""):
        return None
    parts = [int(p) for p in version.split(".")]
    return tuple(parts + [0] * (4 - len(parts)))


def changed(base: str, folder: str) -> bool:
    if git("diff", "--quiet", base, "--", folder).returncode != 0:
        return True
    return bool(git("ls-files", "--others", "--exclude-standard", "--", folder).stdout.strip())


def packages(base: str) -> tuple[dict[str, tuple[str, dict]], dict[str, tuple[str, dict]]]:
    """id -> (folder, manifest), as published at [base] and as it is now."""
    before = {}
    listed = git("ls-tree", "-d", "--name-only", f"{base}:packages").stdout.decode().split()
    for name in listed:
        manifest = at(base, f"packages/{name}/manifest.json")
        if manifest:
            before[manifest["id"]] = (name, manifest)
    now = {}
    for path in sorted((ROOT / "packages").glob("*/manifest.json")):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest["id"] in now:
            raise SystemExit(f"two folders claim {manifest['id']}")
        now[manifest["id"]] = (path.parent.name, manifest)
    return before, now


def check(base: str) -> tuple[list[str], list[str]]:
    before, now = packages(base)
    problems, notes = [], []
    for package_id in sorted(set(before) - set(now)):
        problems.append(f"{package_id} disappeared: keep it published, and pull a bad version in revoked.json")
    for package_id, (folder, manifest) in sorted(now.items()):
        version, min_folio = str(manifest.get("version", "")), str(manifest.get("minFolio", ""))
        if package_id not in before:
            notes.append(f"{package_id}: new at {version}, minFolio {min_folio}")
            continue
        old_folder, old = before[package_id]
        old_version, old_min = str(old.get("version", "")), str(old.get("minFolio", ""))
        if folder == old_folder and not changed(base, f"packages/{folder}"):
            continue
        new_number, old_number = number(version), number(old_version)
        if new_number is None or old_number is None:
            problems.append(f"{package_id}: compare {old_version} and {version} by hand, they are not plain numbers")
        elif new_number <= old_number:
            problems.append(f"{package_id}: files changed, but {version} is not above the published {old_version}")
        if number(old_min) and number(min_folio) and number(min_folio) < number(old_min):
            problems.append(f"{package_id}: minFolio went down from {old_min} to {min_folio}")
        notes.append(f"{package_id}: {old_version} -> {version}, minFolio {old_min} -> {min_folio}")

    path = ROOT / "revoked.json"
    old_list = at(base, "revoked.json")
    new_list = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    if old_list and new_list is None:
        problems.append("revoked.json was removed")
    elif old_list and new_list != old_list:
        if new_list.get("timestamp", 0) <= old_list.get("timestamp", 0):
            problems.append("revoked.json changed without a newer timestamp, so phones may ignore it")
        for kind in ("packages", "incompatible", "sources"):
            for entry in old_list.get(kind, []):
                if entry not in new_list.get(kind, []):
                    problems.append(f"revoked.json lost or rewrote a {kind} entry: {entry.get('id') or entry.get('url')}")
        notes.append(f"revoked.json changed, timestamp {new_list.get('timestamp')}")
    return problems, notes


def main() -> int:
    parser = argparse.ArgumentParser(description="Check that the packages move forward from what is published.")
    parser.add_argument("--base", default="origin/main", help="what is published (default: origin/main)")
    args = parser.parse_args()
    if git("rev-parse", "--verify", "--quiet", f"{args.base}^{{commit}}").returncode != 0:
        print(f"  ✗ {args.base} is not a commit here: run git fetch")
        return 1
    problems, notes = check(args.base)
    for note in notes:
        print(f"    {note}")
    for problem in problems:
        print(f"  ✗ {problem}")
    print(f"release check against {args.base}: " + (f"{len(problems)} problem(s)" if problems else "ok"))
    return 1 if problems else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
