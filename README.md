# Folio Community Tweaks

The jailbreak-inspired tweaks for [Folio](https://github.com/McCal-Codes/folio), published as a signed source.
This is where Folio's first-party tweak packages are written and published. Folio recognizes this address and signing key
as its own, so a newer version here can replace the copy built into the app. Today a phone has to add the source first:
open <https://mccal-codes.github.io/folio-tweaks/> and tap Open in Folio.

| Tweak | Inspired by | What it does |
|---|---|---|
| **Cabinet** | Velox by Phillip Tennen | Swipe up on an app icon for a small panel with its shortcuts, latest notifications and music controls. |
| **Harborline** | Harbor by Evan Swick | Dock icons swell under your finger as you slide along the dock. |
| **Roll Call** | Axon by Nepeta | A row of app icons above Notification Center. Tap one to show only that app. |
| **Palette** | Velvet by NoisyFlake & HiMyNameisUbik | Notification cards take on a soft version of their app's color. |
| **Afterglow** (was Colored Albums) | ColorFlow by David Goldman | The music card and the island's sound bars take on the album art's color. |
| **Flipbook** | Barrel by Aaron Ash and Cylinder by Reed Weichler | Home pages move in 3D as you swipe. |
| **Duet** | Duo Open | The fold animation follows your hinge as you open and close the phone. |
| **StandBy 2** | StandBy by Apple | A big clock and a few things worth a glance while the phone charges on its side. |
| **Tilt** | Barrel by Aaron Ash | A page effect for Flipbook: Home pages lean a little as they pass, turning through their middle. |

The source also lists **[Fold Live](https://github.com/3n1r0pia/fold-live)** by 3n1r0pia, an app of its own (MIT): a
glass fold animation that opens to a picture of Folio's Home. Get installs the APK from its GitHub release, checked
against the checksum and signer in [`app.json`](packages/fold-live/app.json), or sends you to Obtainium. It needs Folio
0.7.0 beta 9 or later, the first that shares its Home picture with it.

Each one is re-created from scratch for Folio, with no tweak code in it, and a package only switches on something
Folio can already do. Every tweak is also in Folio's own Settings, so nothing here is locked behind the source. The
page effect is the exception: Tilt is four numbers (`effect.json`) that Folio's own page engine draws, and installing
it adds it to Flipbook's page in Settings, under From Packages. Folio's own effects (Cube, Inside Cube, Carousel and
Stack) are built into Flipbook, the way Cylinder bundles its own; Tilt stays here as the example of an effect package,
the same one the SDK documents.

## How it's built

```
packages/<name>/    manifest.json, depiction.json and tweaks.json (effect.json for a page effect) for one tweak
assets/             the source's icon, each tweak's icon, page picture, banner and screenshots
artwork/            the drawings behind those pictures, generate.py, which draws them, and banners.py
source.json         the source's name, description, featured package and banners
revoked.json        versions this source pulls, or marks broken on some Folio releases; signed with the index
tools/build.py      packs the packages, builds the index and signs it
tools/folio-pkg.py  the validator, copied from Folio
tools/check-release.py  checks versions, minFolio, the revocation list and every link before a merge
tools/dry-run.py    builds a stand-in copy to try on Folio Dev before publishing
tools/app-release.py  fills in a listed app's app.json from its maker's GitHub release, and checks it
tools/app-updates.sh  opens a pull request for each listed app with a newer release; run by a scheduled job
schema/             the format's JSON Schemas, copied from Folio's docs/sdk/schema
docs/               what a package can change, other package managers, and the update proof
proof/              prepared package versions that are not published; nothing here reaches a phone
```

To check a change before opening a pull request (on Windows, set `PYTHONUTF8=1` first):

```bash
python3 tools/build.py --no-sign
python3 tools/folio-pkg.py validate packages/duet --strict
```

`tools/folio-pkg.py` and `schema/` belong to Folio: change them there and copy them over, never here.

## Updating your own listed app

If this source lists your app (Fold Live, for example), publish a release on your own GitHub repository and you are done.
Every six hours [a job](.github/workflows/app-updates.yml) looks for new releases. When yours is newer than the listing,
it reads the APK, checks it and opens the pull request here for you. A maintainer reads and merges it.

For that, the release needs:

- a plain version tag, like `v1.3.0`, and not marked as a pre-release or a draft
- exactly one APK, signed with the same key as before

Folio's changelog takes the start of your release notes, up to 400 characters. To choose the words yourself, put them
under a `## Folio` heading in the notes.

You can also send an update by hand, for example to change your page with it:

1. Publish the release on your own GitHub repository, with exactly one APK, signed with the same key as before.
   Keep its version name plain, like `1.3.0` or `1.3.0+folio`: Folio compares it with the listing to offer updates.
2. Fork this repository and run `python3 tools/app-release.py packages/<your app> <release tag>`. It reads the APK and
   writes its link, checksum, signer and versionCode to `app.json`, and the version to `manifest.json`. It needs Java and
   Android's build-tools.
3. Add a `changelog` entry for the version to your `depiction.json`, and change the page if you want to.
4. Open a pull request that changes only your package. Its check downloads the APK and compares it with the listing.

Merging publishes it to everyone with this source, so a maintainer reads and merges it. Folio then offers the update in
the Market. A new signing key needs a Folio release too, so write to us before you change it.

Your page is blocks of text and pictures ([format](https://github.com/McCal-Codes/folio/blob/main/docs/sdk/format-v1.md#depictionjson)).
From Folio 0.7.0 beta 9 the text takes headings, numbered and nested lists, quotes, tables and links.

## Releasing a change

Edit the package, raise its `version`, add a changelog entry to its `depiction.json`, and set `minFolio` if what it
changes or says needs a newer Folio. A published version is never reused. Merging to `main` publishes to every phone that
has this source, and there is no separate beta channel. So every merge passes the
[pre-merge gate](docs/beta8-update-proof.md#pre-merge-gate) first, and a bad one is handled as
[rollback](docs/beta8-update-proof.md#rollback-when-a-published-package-is-bad) describes.

Folio also ships a copy of the eight tweaks inside the app, so the Market works with no network. Those copies are not
edited in Folio: its `tools/sync-bundled-tweaks.py` copies them from a pinned commit of this repository and its CI fails
if they differ. [What a package can change](docs/packages.md) lists each package's options and what needs a Folio
release instead.

Every push to `main` builds the site, signs it with the key in the `FOLIO_SOURCE_KEY` secret and publishes it to
<https://mccal-codes.github.io/folio-tweaks/>. Without the key the workflow publishes nothing, because Folio
refuses an unsigned source.

Problems with a tweak: [open an issue](https://github.com/McCal-Codes/folio-tweaks/issues). Community themes and
other packages go to [folio-packages](https://github.com/McCal-Codes/folio-packages).
