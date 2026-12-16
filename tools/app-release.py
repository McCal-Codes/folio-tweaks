#!/usr/bin/env python3
"""Fills in, or checks, an app's `app.json` from the APK its maker published on GitHub.

    python3 tools/app-release.py packages/fold-live v1.3.0     reads that release, writes app.json and the version
    python3 tools/app-release.py packages/fold-live --latest   the same for its newest release, when that is newer than
                                                               the listing, with a changelog entry from its notes
    python3 tools/app-release.py packages/fold-live --check    downloads the listed APK and compares app.json with it
    python3 tools/app-release.py --check                       the same, for every app in packages/

An app (`kind: externalApp`) keeps its APK on its maker's own GitHub releases. The list says which APK, with its
checksum, the certificate that signed it and its versionCode, and Folio refuses a download that differs. None of those
are typed by hand: this reads them from the APK itself.

A new release must be signed by a certificate `app.json` already lists. With another certificate Android can't update
the app in place, and Folio's approved list has to change too, so that is a conversation and not a version bump.

`--latest` is what .github/workflows/app-updates.yml runs, so a maker only has to publish a release. A pre-release or a
draft is left alone. Under a "## Folio" heading in the release notes, a maker can write what Folio's changelog should say.

It needs Java and Android's build-tools (`aapt2` and `apksigner`), found through ANDROID_HOME or --build-tools.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_BYTES = 100 * 1024 * 1024  # what Folio allows an app's APK (format-v1.md, Size)
MAX_NOTES = 400  # the longest changelog entry Folio reads (depiction.schema.json)
PLAIN = re.compile(r"v?(\d+(?:\.\d+){0,3})\Z")  # a release tag that is a version and nothing else
VERSION_NAME = re.compile(r"v?\d+(\.\d+){0,3}([-+][0-9A-Za-z.+-]+)?\Z")
RELEASE = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/releases/download/([^/]+)/([^/]+\.apk)\Z")


def fail(message: str) -> None:
    sys.exit(f"app-release: {message}")


def fetch(url: str, limit: int) -> bytes:
    headers = {"User-Agent": "folio-tweaks"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"  # for the API's rate limit; never sent elsewhere
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        fail(f"{url} is larger than {limit} bytes")
    return data


def build_tools(given: str | None) -> pathlib.Path:
    if given:
        return pathlib.Path(given)
    home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    found = [p for p in pathlib.Path(home, "build-tools").glob("*") if p.is_dir()] if home else []
    if not found:
        fail("set ANDROID_HOME, or pass --build-tools, to a folder with aapt2 and apksigner")
    return max(found, key=lambda p: [int(n) for n in re.findall(r"\d+", p.name)])


def run(*command: str) -> str:
    done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        fail(f"{pathlib.Path(command[0]).name} refused the APK: {(done.stderr or done.stdout).strip()[:400]}")
    return done.stdout


def identity(apk: pathlib.Path, tools: pathlib.Path) -> dict:
    """What Android will say the APK is: its package, versionCode and the certificates that signed it."""
    aapt2 = next((p for p in (tools / "aapt2", tools / "aapt2.exe") if p.is_file()), None)
    apksigner = tools / "lib" / "apksigner.jar"
    if not aapt2 or not apksigner.is_file():
        fail(f"no aapt2 and apksigner in {tools}")
    badging = run(str(aapt2), "dump", "badging", str(apk))
    package = re.search(r"^package: name='([^']+)' versionCode='(\d+)' versionName='([^']*)'", badging, re.M)
    if not package:
        fail("the APK doesn't name its package")
    java = str(pathlib.Path(os.environ["JAVA_HOME"], "bin", "java")) if os.environ.get("JAVA_HOME") else "java"
    signers = re.findall(r"certificate SHA-256 digest: ([0-9a-f]{64})", run(java, "-jar", str(apksigner), "verify", "--print-certs", str(apk)))
    if not signers:
        fail("the APK isn't signed")
    if not VERSION_NAME.match(package[3]):
        print(f"note: the APK calls itself \"{package[3]}\". Folio before 0.7.0 beta 10 can't read that as a version, so it "
              "won't offer updates to people who have it. Use a plain 1.3.0, or 1.3.0+name to keep a label.")
    return {"id": package[1], "signerSha256": sorted(set(signers)), "versionCode": int(package[2])}


def inspect(url: str, tools: pathlib.Path) -> dict:
    if not RELEASE.match(url):
        fail(f"{url} isn't an APK on a GitHub release")
    data = fetch(url, MAX_BYTES)
    with tempfile.TemporaryDirectory() as folder:
        apk = pathlib.Path(folder, "app.apk")
        apk.write_bytes(data)
        return {"url": url, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data), **identity(apk, tools)}


def load(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: pathlib.Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def repository(manifest: dict) -> str:
    """The maker's GitHub repository, from the listing's own `via`."""
    for via in manifest.get("via", []):
        found = re.match(r"https://github\.com/([\w.-]+/[\w.-]+?)/?\Z", via.get("repoUrl", ""))
        if found:
            return found[1]
    fail(f"{manifest.get('id')} names no GitHub repository in `via`")


def named(manifest: dict) -> set[str]:
    return {via["id"] for via in manifest.get("via", []) if via.get("id")}


def problems(manifest: dict, listed: dict, found: dict) -> list[str]:
    """Every way the listing differs from the APK, in words its maker can act on."""
    out = []
    release = RELEASE.match(listed["url"])
    if not release or release[1].lower() != repository(manifest).lower():
        out.append(f"url is not a release of {repository(manifest)}, the repository the listing names")
    if found["id"] not in named(manifest):
        out.append(f"the APK is {found['id']}, which the listing's `via` doesn't name")
    for key in ("sha256", "size", "versionCode"):
        if listed.get(key) != found[key]:
            out.append(f"{key} is {listed.get(key)}, but the APK's is {found[key]}")
    if sorted(listed.get("signerSha256", [])) != found["signerSha256"]:
        out.append(f"signerSha256 is {listed.get('signerSha256')}, but the APK's is {found['signerSha256']}")
    return out


def check(folder: pathlib.Path, tools: pathlib.Path) -> bool:
    listed = load(folder / "app.json")
    wrong = problems(load(folder / "manifest.json"), listed, inspect(listed["url"], tools))
    print(f"{folder.name}: " + ("\n  ".join(["does not match its APK", *wrong]) if wrong else "matches its APK"))
    return not wrong


def release_of(repo: str, which: str) -> dict:
    """A release as GitHub describes it: `which` is "latest", or "tags/<tag>"."""
    return json.loads(fetch(f"https://api.github.com/repos/{repo}/releases/{which}", 5_000_000))


def number(version: str) -> tuple[int, ...]:
    """1.2 and 1.2.0 are the same version."""
    parts = [int(n) for n in version.split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def changelog_notes(body: str | None) -> str:
    """What a release's notes say, short enough for Folio's changelog: its "## Folio" section when it has one, or else the
    start of the notes, cut between lines. Code, HTML, pictures and GitHub's own "Full Changelog" line are left out."""
    body = re.sub(r"```.*?(```|\Z)", "", (body or "").replace("\r\n", "\n"), flags=re.S)
    body = re.sub(r"<!--.*?(-->|\Z)|<[^>\n]+>|!\[[^\]]*\]\([^)]*\)", "", body, flags=re.S)
    own = re.search(r"^##[ \t]+Folio[ \t]*\n(.*?)(?=^#{1,2}[ \t]|\Z)", body, re.M | re.S | re.I)
    if own:
        body = own[1]
    lines = [line.rstrip() for line in body.split("\n")]
    lines = [line for line in lines if not re.match(r"#{1,6}\s|\**Full Changelog", line.strip())]
    lines = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip().split("\n")  # one empty line between paragraphs at most
    kept: list[str] = []
    for line in lines:
        if len("\n".join([*kept, line])) > MAX_NOTES:
            break
        kept.append(line)
    if any(kept):
        return "\n".join(kept).strip()
    if not any(lines):
        return "See the release on GitHub for what changed."
    cut = lines[0][:MAX_NOTES - 1]  # one long paragraph: as many whole sentences as fit, or whole words
    end = max(cut.rfind(mark) for mark in (". ", "! ", "? "))
    return cut[:end + 1] if end > 0 else cut.rsplit(" ", 1)[0] + "…"


def with_changelog(depiction: dict, version: str, date: str, notes: str) -> dict:
    """The page with an entry for [version] on top of its changelog. A new changelog goes above the links."""
    blocks = depiction["blocks"]
    block = next((b for b in blocks if b.get("type") == "changelog"), None)
    if block is None:
        block = {"type": "changelog", "entries": []}
        blocks.insert(next((i for i, b in enumerate(blocks) if b.get("type") in ("link", "donation")), len(blocks)), block)
    if all(entry["version"] != version for entry in block["entries"]):
        block["entries"].insert(0, {"version": version, "date": date, "notes": notes})
    return depiction


def latest(folder: pathlib.Path, tools: pathlib.Path | None) -> None:
    """Moves [folder] to its maker's newest release, or leaves it alone when the listing already has it."""
    manifest = load(folder / "manifest.json")
    release = release_of(repository(manifest), "latest")
    tag = release["tag_name"]
    offered, listed = PLAIN.match(tag), PLAIN.match(manifest["version"])
    if not offered:
        fail(f"{folder.name}: the newest release is tagged {tag}, which isn't a plain version such as v1.3.0")
    if not listed:
        fail(f"{folder.name}: the listing's version, {manifest['version']}, isn't a plain one, so update it by hand")
    if number(offered[1]) <= number(listed[1]):
        print(f"{folder.name}: {manifest['version']} is the newest")
        return
    update(folder, tag, tools or build_tools(None), release)
    page = folder / manifest.get("depiction", "depiction.json")
    save(page, with_changelog(load(page), offered[1], release["published_at"][:10], changelog_notes(release.get("body"))))


def update(folder: pathlib.Path, tag: str, tools: pathlib.Path, release: dict | None = None) -> None:
    manifest, path = load(folder / "manifest.json"), folder / "app.json"
    repo = repository(manifest)
    release = release or release_of(repo, f"tags/{urllib.parse.quote(tag, safe='')}")
    apks = [a["browser_download_url"] for a in release["assets"] if a["name"].endswith(".apk")]
    if len(apks) != 1:
        fail(f"release {tag} of {repo} has {len(apks)} APKs; it needs exactly one")
    found = inspect(apks[0], tools)
    if found["id"] not in named(manifest):
        fail(f"{tag} is {found['id']}, which the listing's `via` doesn't name")
    before = load(path) if path.is_file() else None
    if before and not set(found["signerSha256"]) <= set(before.get("signerSha256", [])):
        fail(f"{tag} is signed by {found['signerSha256']}, not by a certificate app.json lists")
    if before and found["versionCode"] < before.get("versionCode", 0):
        fail(f"{tag} has versionCode {found['versionCode']}, lower than the listed {before['versionCode']}")
    plain = PLAIN.match(tag)
    if plain:
        manifest["version"] = plain[1]
        save(folder / "manifest.json", manifest)
    else:
        print(f"{tag} isn't a plain version, so set `version` in manifest.json yourself")
    del found["id"]
    save(path, found)
    print(f"{folder.name}: now {tag}. Check its changelog entry in depiction.json, then open a pull request.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("package", nargs="?", type=pathlib.Path)
    parser.add_argument("tag", nargs="?")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--latest", action="store_true")
    parser.add_argument("--build-tools")
    args = parser.parse_args()
    if args.latest and args.package and not args.tag and not args.check:
        latest(args.package, pathlib.Path(args.build_tools) if args.build_tools else None)
    elif args.check and not args.tag and not args.latest:
        folders = [args.package] if args.package else sorted(p.parent for p in (ROOT / "packages").glob("*/app.json"))
        if folders and not all([check(folder, build_tools(args.build_tools)) for folder in folders]):
            sys.exit(1)
    elif args.package and args.tag and not args.check and not args.latest:
        update(args.package, args.tag, build_tools(args.build_tools))
    else:
        parser.error("give a package with a release tag or --latest, or --check")


if __name__ == "__main__":
    main()
