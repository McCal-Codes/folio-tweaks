# Beta 8 proof: a package update reaches an unchanged Folio

**Prepared, not run.** Nothing under `proof/` is built or published. Each publishing step needs the owner's explicit
go-ahead and goes through this repository's own [publish workflow](../.github/workflows/publish.yml): merge to `main`,
which signs with the `FOLIO_SOURCE_KEY` secret. No key is handled by hand, and there is no other route.

What it shows: with one beta 8 APK installed and never replaced, a Flipbook page effect visibly changes and a Duet
preset changes, both delivered by the signed source.

Decided by the owner on 4 December 2026: the visible change is Tilt 1.0.0 to 1.1.0 (18° to 40°), beside a Flipbook
update that changes only its page; and Folio adds this source by default for everyone.

## Read before approving

- **Every merge reaches every install.** There is no beta channel. It also reaches older Folio releases whose owners
  added this source by hand, wherever `minFolio` allows.
- **The Duet step waits for a Folio fix** ([below](#the-duet-step-waits-for-the-fix)).
- **Tilt may come back unselected.** Folio up to 0.7.0 beta 7 removes and re-adds a page effect on update, which
  leaves it unchosen (found by reading the code, not yet seen on a device). If beta 8 does not fix that, choosing Tilt
  again is part of the proof and is recorded as the bug, not hidden.
- **Why Tilt and not Flipbook's own effects.** Cube, Inside Cube, Carousel and Stack are drawn by Folio. A package
  cannot change them. The effect a package can change is an add-on that Flipbook plays, which today is Tilt.
- Nothing here flashes: the changes are a larger page lean and a different fold style.

## The Duet step waits for the fix

Folio up to 0.7.0 beta 7 gives a Duet option that a new version **starts** setting the package's value, even over the
person's own choice. The published Duet sets nothing, so the first preset necessarily starts setting something. Until
that is fixed, no Duet preset update can honestly claim that the person's choice of that setting survives.

- Stage 2 is published only after the beta 8 APK itself contains the fix, shown by the dry run. The APK must not
  change during the proof, so the fix cannot be added later.
- `minFolio` cannot protect anyone: it ignores the beta suffix, so `0.7.0` includes betas 1 to 7. Someone on one of
  those who added this source by hand and installed Duet still has their style and frost replaced.
- If beta 8 ships without the fix, do not publish stages 2 or 3. Record step 3 of the proof as not met.

**The setting step 3 uses is Style.** The preset names it, so keeping it is a real test of the fix: set Classic Glass,
and expect it to stay while Frost, which the person left alone, takes the preset's value. Plays When is set to Opening
as well, as a control. No preset names it, so it survives with or without the fix and proves nothing about it.

## Versions

| Package | Baseline | Stage 1 | Stage 2 (needs the fix) | Stage 3 (optional) |
|---|---|---|---|---|
| Tilt `com.mccal.folio.effect.tilt` | 1.0.0: 18°, shrink 0.08 | 1.1.0: 40°, shrink 0.18 | | |
| Flipbook `com.mccal.folio.flipbook` | 1.0.1 | 1.0.2: page wording only | | |
| Duet `com.mccal.folio.duet` | 1.0.1: sets no options | | 1.1.0: style `deep`, frost 1.6 | 1.2.0: style `subtle`, frost 0.5 |

Tilt's baseline keeps version 1.0.0 although the baseline publish rebuilds its package: only the path its manifest
gives for its page changes, so that the page loads. A higher version would offer an update, which on Folio up to
0.7.0 beta 7 leaves Tilt unchosen.

The files are in [`proof/beta8`](../proof/beta8). All stages built and validated on a temporary copy on 4 December
2026. If this repository has moved on since, redo them from the current packages rather than copying old files over
newer ones.

## Pre-merge gate

For every merge to `main`, not only this proof. All of it passes before asking for the go-ahead, and the pull request
says so.

1. **The files are valid.** Build, then check each changed package:

   ```powershell
   $env:PYTHONUTF8 = '1'; python tools/build.py --no-sign
   ```

   ```powershell
   $env:PYTHONUTF8 = '1'; python tools/folio-pkg.py validate packages/duet --strict
   ```

2. **Versions only move forward, and every link resolves.** The check builds the site in a temporary copy and looks up
   every path the list, the packages' pages and the web page name.

   ```powershell
   git fetch origin
   ```

   ```powershell
   $env:PYTHONUTF8 = '1'; python tools/check-release.py
   ```

3. **`minFolio` is right.** For each changed package the check prints, name the newest thing that version sets or
   says, and the first Folio release that has it. `minFolio` is at least that. Use `requires.features` as well where
   Folio can detect the capability (page effect channels). Because the beta suffix is ignored, something that is only
   right from a later beta cannot be protected by `minFolio` at all: do not publish it while earlier betas matter.
4. **No new Duet option by accident.** If a `tweaks.json` starts setting an option the published version did not set,
   the fix above must be in the Folio people have, and the changelog says what it replaces.
5. **Dry run on a phone.** The Folio tool has no `folio-pkg serve` command, and a release APK refuses an unsigned or
   local source, so this runs on **Folio Dev built from the exact beta 8 commit**, over `localhost`.

   ```powershell
   $env:PYTHONUTF8 = '1'; python tools/dry-run.py "$env:TEMP\folio-dry-run"
   ```

   Run the two commands it prints (a static file server and `adb reverse`). In Folio Dev: Market › Sources › Add a
   local source (Folio Dev), install the stand-ins (their ids start `dev.dryrun.`), set what the test needs. Do not
   have the real packages installed beside them. Then build the new versions into the same folder, refresh the source
   and update:

   ```powershell
   $env:PYTHONUTF8 = '1'; python tools/dry-run.py "$env:TEMP\folio-dry-run" --stage proof/beta8/stage1
   ```

   For a normal release, leave out `--stage` and run it first on a checkout of `main`, then on the branch. Add
   `--stage proof/beta8/stage2` for the Duet check, with Style set to Classic Glass first. Afterwards stop the server
   and run `adb reverse --remove tcp:8787`.

   **What the dry run cannot show:** the signature, a signed copy taking the place of a package built into Folio, and
   revocation (a local source's revocation list is not read). The signed beta 8 APK first sees a package after the
   merge.
6. **The owner says yes to this merge.**

## 0. Before beta 8 is built

1. With the owner's go-ahead, merge the eight-package branch here. That publishes the baseline, so the gate applies to
   it too (its dry run needs Folio Dev from the current code).
2. Check what is live, a package's page included:

   ```powershell
   Invoke-RestMethod https://mccal-codes.github.io/folio-tweaks/entry.json
   ```

   ```powershell
   (Invoke-RestMethod https://mccal-codes.github.io/folio-tweaks/index.json).packages | Select-Object id, version
   ```

   ```powershell
   (Invoke-RestMethod https://mccal-codes.github.io/folio-tweaks/assets/com.mccal.folio.effect.tilt/depiction.json).blocks.Count
   ```

   `keyId` is `7028F4F54A35A055`, and the versions are the baseline column plus Cabinet 1.0.2, Harborline 1.0.2,
   Roll Call 1.0.1, Palette 1.0.1, Afterglow 1.0.1 and StandBy 2 1.0.1.
3. In Folio, pin that commit: `python3 tools/sync-bundled-tweaks.py update --commit <sha>`, then merge.
4. Build beta 8 by Folio's normal release process, with the source added by default and the Market open.

## 1. The device, before anything newer exists

Use one APK from here to the end. Record its identity first:

```powershell
adb shell dumpsys package com.mccal.folio | Select-String "versionName|versionCode|lastUpdateTime"
```

```powershell
adb shell "sha256sum `$(pm path com.mccal.folio | head -1 | cut -d: -f2)"
```

1. Market › Sources. Folio Community Tweaks should be there without adding it. If it is not, record that as a failure
   of the default source, then add `https://mccal-codes.github.io/folio-tweaks/` by hand to carry on. Check that the
   fingerprint matches the one on that web page (it starts `7028 F4F5 4A35 A055`).
2. Install Flipbook, then Tilt. On Flipbook's page in Settings, under From Packages, choose Tilt.
3. Install Duet. On Duet's page in Settings › Tweaks set Style to Classic Glass and Plays When to Opening. Leave Frost.
4. Capture: Market's installed list with versions; the source's page (name, address, key); Duet's page; a screen
   recording of one slow swipe between Home pages with Tilt, and one fold open and close.

## 2. Publish stage 1: Tilt and Flipbook (owner's go-ahead)

1. Branch from `main` here and copy the stage over the packages:

   ```powershell
   Copy-Item proof/beta8/stage1/* packages/ -Recurse -Force
   ```

2. Set the new changelog entries' `date` to the day of publishing.
3. Pass the [pre-merge gate](#pre-merge-gate).
4. Open a pull request; its check must pass. Merge. The publish run must finish green. Record the commit and the run.
5. Confirm the new versions in the live `index.json` (GitHub Pages can take about ten minutes).

On the same APK: Market › Sources › Folio Community Tweaks › Refresh. Tilt 1.1.0 is offered and waits for a tap.
Flipbook 1.0.2 changes no setting, so it may update by itself if automatic updates are on: record which happened.
Update Tilt. Check whether it is still chosen; if not, choose it again and record that. The same slow swipe now leans
clearly further and steps back more.

## 3. Publish stage 2: the Duet preset (needs the fix, owner's go-ahead)

1. Publish `proof/beta8/stage2` the same way.
2. Refresh and update Duet. Expect: Style stays Classic Glass, Frost becomes 1.6, Plays When is still Opening.
3. Tap Undo before dismissing it, check Duet 1.0.1 is back with the same three settings as before the update, then
   update again.

## 4. Proof that the APK never changed

Capture the same screens and recordings as in step 1.4, then the two `adb` commands again. Version, version code,
install time and APK hash must all be identical to the first reading.

## 5. Stage 3, optional

Publish `proof/beta8/stage3` the same way. Expect: Style stays Classic Glass, Frost becomes 0.5 (the person never
moved it from the preset's 1.6), Plays When is still Opening.

## Rollback: when a published package is bad

A published version is never lowered, reused or edited, and reverting the commit does not help: phones that have the
bad version are not offered an older one. There are three tools, and each is a merge to `main`, with the gate (as far
as it applies) and the owner's go-ahead.

**Supersede** (wrong values or wording, nothing broken). Publish a higher version with the last good content. A setting
the bad version changed returns only if the new version names the good value and the person has not moved it since.
Dropping an option from `tweaks.json` leaves everyone with whatever they have. So to undo the Duet preset, name the
values to go back to; Folio cannot know what each person had before. Stand-down versions for this proof: Tilt 1.1.1
with 18° and 0.08.

**Pull** (crashes, breaks Home, or must not stay on). Add the bad version to `revoked.json`, raise its `timestamp`,
and publish the superseding version in the same merge:

```json
{ "packages": [{ "id": "com.mccal.folio.effect.tilt", "versions": ["1.1.0"], "reason": "Pages stop turning" }] }
```

```powershell
[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
```

- The pulled version cannot be installed or updated to. A phone that has it turns it off the next time Home starts or
  the source is refreshed by hand, shows the reason and keeps the settings.
- The higher version is then offered; installing it turns the package back on. Folio's installer tests cover that for
  a turned-off package; it has not been seen on a phone for a pulled one.
- Never remove or rewrite an entry. `"*"` pulls every version.
- This reaches copies installed from this source. A copy built into Folio answers only to Folio's own list, which
  ships with a Folio release.

**Mark incompatible** (breaks only on some Folio releases, Folio 0.7.0 or later reads it). Add an `incompatible` entry
with `id`, `versions`, `folio` and `reason`. Installed copies keep working; new installs and updates are refused.

After any of them: confirm the live `revoked.json` and `index.json`, refresh the source by hand on a test phone and
see the result. Phones act when they next refresh, so a rollback is not instant, and one that never refreshes keeps
what it has. If a merge breaks the build, nothing new is published and the last site stays up, but the weekly
re-signing fails too and Folio stops installing from an index older than 14 days: fix `main` promptly.

## What to keep

The APK's version, code and SHA-256 (before and after); the source address and key id; the publishing commit and run
for each stage; the live `index.json` after each; package ids with before and after versions; screenshots and
recordings from both sides; the dry run's result; and anything that differed from the "Expect" lines.
