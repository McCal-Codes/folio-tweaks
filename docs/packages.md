# What a package here can change

A Folio package is data. It switches on, or sets, something the installed Folio already knows how to do. It carries no
code ([ADR 0004](https://github.com/McCal-Codes/folio/blob/main/docs/adr/0004-declarative-first.md)), and the format is
[Folio's package format v1](https://github.com/McCal-Codes/folio/blob/main/docs/sdk/format-v1.md).

## What an update can do, and what needs a Folio release

| A new package version can change | Needs a new Folio release |
|---|---|
| Name, description, page, changelog, icon and pictures | A new tweak or a new capability |
| `version` and `minFolio` | A new renderer, animation or hinge algorithm |
| Whether the tweak is turned on, and on which screens | What a tweak does once it is on |
| Duet's `style`, `direction`, `intensity`, `frost`, `darkening` and `perspective` | A new Duet style, option or value |
| Harborline's, Palette's, Afterglow's and StandBy 2's settings, from Folio 0.7.0 beta 10 ([below](#settings-for-the-other-tweaks)) | A setting the tweak's own page doesn't have |
| A page effect's numbers and channels (`effect.json`) | A new built-in page effect, or a channel the engine does not draw |
| | Opening a feature that is closed in the app |

When a version changes or advertises something that only a newer Folio does, set `minFolio` to that Folio. Folio
compares the version number without its beta suffix, so `0.7.0` admits every 0.7.0 beta: something added in a later
beta cannot be required that way. A requirement the app can detect (`requires.features`) is better where one exists.
From beta 9, `"depends": ["com.mccal.folio (>= 0.7.0~beta.10)"]` names an exact beta; `tools/folio-pkg.py` says which
capability has to go with it.

A companion app, such as a keyboard or another helper with its own APK, is not a tweak. It is listed with kind
`externalApp`, and Android installs it ([other package managers](external-package-managers.md)).

## The packages

| Package | Id | Switches on | Needs Folio | A package sets | People set in Folio |
|---|---|---|---|---|---|
| Cabinet | `com.mccal.folio.cabinet` | `appPanels` | 0.6.6 | on or off, screens | on or off, screens |
| Harborline | `com.mccal.folio.harborline` | `dockMagnify` | 0.6.6 | on or off, screens | swell amount (Subtle, Standard, Strong), tick |
| Roll Call | `com.mccal.folio.roll-call` | `notificationAppRow` | 0.6.6 | on or off, screens | on or off, screens |
| Palette | `com.mccal.folio.palette` | `tintNotifications` | 0.6.6 | on or off, screens | app menu tint, island tint |
| Afterglow | `com.mccal.folio.colored-albums` | `tintMedia` | 0.6.6 | on or off, screens | music card, island |
| Flipbook | `com.mccal.folio.flipbook` | `pageEffects` | 0.7.0 | on or off, screens | the effect: Cube, Inside Cube, Carousel, Stack or an installed one |
| Duet | `com.mccal.folio.duet` | `duet` | 0.7.0 | on or off, screens, the six options above | the same options, case-fit clearance, tabletop and the rest of Duet's page |
| StandBy 2 | `com.mccal.folio.standby-2` | `standby2` | 0.7.0 | on or off, screens | clock look and color, Now Playing, Up Next, timers, notifications, night mode and color, brightness, sunrise, off the charger, ambient lamp, steady clock |
| Tilt | `com.mccal.folio.effect.tilt` | a page effect | 0.6.8 | `maxRotation`, `pivot`, `shrink`, `cameraWidths` | whether it is the chosen effect |

"A package sets" is what every Folio in the table's "Needs Folio" column takes. From 0.7.0 beta 10 a package
can also set Harborline's, Palette's, Afterglow's and StandBy 2's own settings ([below](#settings-for-the-other-tweaks)).

Ids are permanent: Afterglow keeps `com.mccal.folio.colored-albums`.

Defaults in the packages themselves: every tweak bundle sets `enabled: true` on both screens, and none sets an option,
so installing Duet leaves Folio's Duet defaults (style Duo Clip, plays both ways, frost, shade and tilt at 1). Tilt is
`maxRotation` 18, `pivot` center, `shrink` 0.08, `cameraWidths` 3.5.

Duet's options and the ranges a package may use:

| Option | Values | Folio's default |
|---|---|---|
| `style` | `clip`, `iphone`, `duo`, `classic`, `deep`, `subtle`, `minimal` | `clip` |
| `direction` | `both`, `opening`, `closing` | `both` |
| `frost` | 0 to 2 | 1 |
| `darkening` (Shade) | 0 to 2 | 1 |
| `perspective` (Tilt) | 0 to 1.33 | 1 |
| `intensity` | 0.3 to 1.5 | Folio's own |

### Settings for the other tweaks

From Folio 0.7.0 beta 10, a package can also set what Harborline, Palette, Afterglow and StandBy 2 offer on their own
pages. The names and values are in
[Folio's package format v1](https://github.com/McCal-Codes/folio/blob/main/docs/sdk/format-v1.md). A switch is `true`
or `false`; everything else is text.

```json
{ "tweaks": [{ "id": "standby2", "enabled": true, "options": { "tentColor": "warm" } }] }
```

`tools/folio-pkg.py` checks their shape, not their names: a misspelled setting passes here and Folio skips it, so try
the package on a phone before it is published. A Folio older than beta 10 skips them all and turns the tweak on as it
comes. If the package is nothing without them, have it depend on beta 10 as above.

Page effect numbers are held to what the engine draws well: `maxRotation` -90 to 90, `shrink` 0 to 0.3, `cameraWidths`
1.5 to 4. Folio's `channels` curves need `minFolio` 0.7.0 and `tweaks.pageEffects.channels`
([schema](../schema/v1/effect.schema.json)).

## What happens to someone's settings on an update

- A setting both versions set the same way is left as the person has it.
- A setting the new version changes takes the new value, unless the person had moved it off the old version's value.
- Up to Folio 0.7.0 beta 7, a Duet option the old version did not set at all takes the new version's value, even over
  the person's own choice. A fix is planned. Until it is in the Folio people have, a version should not start setting an
  option unless replacing that choice is the point, and its changelog says so.
- Updating automatically happens only when the new version changes nothing about settings. Otherwise it waits for a tap.

## Where the files are edited

Everything about a package is edited here and nowhere else: `packages/<name>/`, `assets/` and `artwork/`. Folio's
bundled copies are generated from a pinned commit. `schema/` and `tools/folio-pkg.py` go the other way: they are copies
of Folio's.
