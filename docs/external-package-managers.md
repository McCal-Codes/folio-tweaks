# Other Android package managers

Nothing here is built or planned for a release. It records where another package manager on Android, including one that
uses root, could connect to Folio's packages, and which jobs would stay its own.

## The line

Folio's packages are declarative data that Folio applies to itself
([ADR 0004](https://github.com/McCal-Codes/folio/blob/main/docs/adr/0004-declarative-first.md)). Folio never runs code
from a package and never uses root to install one. Anything that installs software, changes the system or needs root is
a different job, and belongs to a different program that the person chose and trusts separately.

## Where it could connect

| Point | What exists today | What another manager could do with it |
|---|---|---|
| The source itself | Static files over HTTPS: `entry.json` and its signature, `key.pub`, `index.json`, `revoked.json` and its signature, `packages/*.foliopkg`, `assets/` | Read the list, verify it the way Folio does, and show or mirror it. No server or API is needed |
| `folio://source/<url-encoded https URL>` | Opens Folio's Add a Source sheet, filled in; the person still confirms the key fingerprint | Offer "add this source to Folio" |
| `folio://package/<id>` | Opens the package's page, when a source the person added lists it | Send someone to Folio to get a tweak |
| A shared `.foliopkg` file | Opens Folio's install sheet; without a signature it says Unknown developer | Hand Folio a file it downloaded |
| An `externalApp` listing | Folio points at the Play Store, F-Droid or Obtainium (`via`), and can hand a signed, checksummed APK to Android when the listing names `signerSha256` | The route for a companion app. Another store could be added to `via` by a Folio release |

A new way in, such as another `via` store, an intent that asks Folio what is installed, or a callback after an install,
is a change to Folio and to the format. Each needs its own decision and threat-model entry
([threat model](https://github.com/McCal-Codes/folio/blob/main/docs/sdk/threat-model.md)).

## Who would own what

| The external manager | Folio |
|---|---|
| Installing, updating and removing APKs, root modules and system files | Installing, updating, turning off and removing Folio packages |
| Asking for root, and everything done with it | Nothing with root on a package's behalf |
| Its own repositories, signatures, trust prompts and revocation | Folio sources, their pinned keys, author signatures and revocation lists |
| Dependencies and conflicts between its own packages | `requires`, `depends`, `conflicts`, `breaks` and `minFolio` between Folio packages |
| Recovery when a system change breaks the phone | Safe Mode and Undo for Folio's own changes |
| Telling the person what it changed outside Folio | Telling the person what a package changes inside Folio |

The rules that follow from the split:

- Folio does not treat another manager's word as a signature. A package it hands over is verified like any file.
- Folio does not report a companion app as one of its tweaks, and removing a Folio package never uninstalls an app.
- A tweak that only works with root is not a Folio tweak bundle. If Folio should read from a rooted helper, that is a
  capability Folio implements and gates, as it does for its own root features, and a package can only switch it on.

## Sileo and APT

Sileo-style APT repositories are not supported, and this page does not decide whether they ever will be. Folio's version
ordering already follows Debian's rules, but reading APT indexes, `.deb` files, their signing and their install scripts
is a separate product decision with its own security review. A `.deb` can carry code and install scripts that run with
the installer's rights, which is exactly what a Folio package cannot.
