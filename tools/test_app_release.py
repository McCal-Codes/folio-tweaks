#!/usr/bin/env python3
"""Tests for app-release.py: which release counts as newer, what becomes the changelog, and that a new signer is refused.

    python3 tools/test_app_release.py        needs no network and no Android tools
"""

import importlib.util
import json
import pathlib
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location("app_release", pathlib.Path(__file__).with_name("app-release.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

SIGNER = "a" * 64


class Latest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = pathlib.Path(temporary.name)
        via = [{"store": "obtainium", "id": "dev.app", "repoUrl": "https://github.com/maker/app"}]
        tool.save(self.folder / "manifest.json", {"id": "dev.app", "version": "1.2.0", "depiction": "depiction.json", "via": via})
        tool.save(self.folder / "app.json", {"url": "old", "sha256": "old", "size": 1, "signerSha256": [SIGNER], "versionCode": 12})
        tool.save(self.folder / "depiction.json", {"blocks": [{"type": "markdown", "text": "x"}, {"type": "link", "title": "t", "url": "u"}]})

    def latest(self, tag, signer=SIGNER, code=13, apks=1):
        release = {
            "tag_name": tag, "published_at": "2026-12-15T21:37:00Z", "body": "- Faster",
            "assets": [{"name": f"{n}.apk", "browser_download_url": f"https://github.com/maker/app/releases/download/{tag}/{n}.apk"}
                       for n in range(apks)],
        }
        found = {"url": "new", "sha256": "new", "size": 2, "id": "dev.app", "signerSha256": [signer], "versionCode": code}
        with mock.patch.object(tool, "release_of", return_value=release), \
                mock.patch.object(tool, "inspect", return_value=found) as inspect:
            tool.latest(self.folder, self.folder)
        return inspect.called

    def read(self, name):
        return json.loads((self.folder / name).read_text(encoding="utf-8"))

    def refusal(self, *args, **more):
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        with self.assertRaises(SystemExit) as stopped:
            self.latest(*args, **more)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.folder.iterdir()}, "a refused release changes nothing")
        return str(stopped.exception)

    def test_a_newer_release_updates_the_listing_and_its_changelog(self):
        self.latest("v1.10.0")  # newer than 1.2.0 as a version, older as text
        self.assertEqual("1.10.0", self.read("manifest.json")["version"])
        self.assertEqual({"url": "new", "sha256": "new", "size": 2, "signerSha256": [SIGNER], "versionCode": 13}, self.read("app.json"))
        blocks = self.read("depiction.json")["blocks"]
        self.assertEqual(["markdown", "changelog", "link"], [b["type"] for b in blocks])
        self.assertEqual([{"version": "1.10.0", "date": "2026-12-15", "notes": "- Faster"}], blocks[1]["entries"])

    def test_the_same_or_an_older_release_is_left_alone(self):
        for tag in ("v1.2.0", "1.2", "v1.1.9"):
            self.assertFalse(self.latest(tag), "its APK isn't even downloaded")
            self.assertEqual("1.2.0", self.read("manifest.json")["version"])

    def test_another_signer_is_refused(self):
        self.assertIn("not by a certificate", self.refusal("v1.3.0", signer="b" * 64))

    def test_a_lower_version_code_is_refused(self):
        self.assertIn("lower than the listed", self.refusal("v1.3.0", code=11))

    def test_two_apks_or_an_odd_tag_are_refused(self):
        self.assertIn("exactly one", self.refusal("v1.3.0", apks=2))
        self.assertIn("isn't a plain version", self.refusal("nightly"))


class Changelog(unittest.TestCase):
    def test_the_makers_own_folio_section_wins(self):
        self.assertEqual("Just this.", tool.changelog_notes("## What's new\n- A\n\n## Folio\nJust this.\n\n## Thanks\nYou"))

    def test_headings_code_html_and_githubs_line_are_left_out(self):
        body = "## What's Changed\r\n- One\r\n```sh\nrm\n```\r\n<b>- Two</b>\r\n![p](x.png)\r\n\r\n**Full Changelog**: https://x"
        self.assertEqual("- One\n\n- Two", tool.changelog_notes(body))

    def test_it_never_runs_past_what_folio_reads(self):
        lines = tool.changelog_notes("\n".join(f"- Change number {n}" for n in range(60)))
        self.assertLessEqual(len(lines), tool.MAX_NOTES)
        self.assertRegex(lines.split("\n")[-1], r"^- Change number \d+$")
        self.assertTrue(tool.changelog_notes("A sentence here. " * 60).endswith("here."))
        for long in ("word " * 200, "x" * 900):
            self.assertTrue(0 < len(tool.changelog_notes(long)) <= tool.MAX_NOTES)

    def test_empty_notes_still_say_something(self):
        for body in (None, "", "## Only a heading", "\n\n"):
            self.assertEqual("See the release on GitHub for what changed.", tool.changelog_notes(body))

    def test_an_entry_is_added_once_on_top(self):
        page = {"blocks": [{"type": "changelog", "entries": [{"version": "1.0.0", "notes": "First"}]}]}
        for _ in range(2):
            tool.with_changelog(page, "1.1.0", "2026-12-15", "Second")
        self.assertEqual(["1.1.0", "1.0.0"], [e["version"] for e in page["blocks"][0]["entries"]])


if __name__ == "__main__":
    unittest.main()
