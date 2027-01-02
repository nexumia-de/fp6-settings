---
type: Playbook
title: Install
description: Install FP6 Settings for one user or system-wide, add the polkit actions, how releases are made and what is not set up yet.
tags: [install, meson, polkit]
generated: { by: claude-code/2.1.332, at: 2026-12-10T20:01:00Z }
---

# For one user

No root needed; the app appears in the app grid.

```sh
git clone --recurse-submodules https://github.com/nexumia-de/fp6-settings.git
```

```sh
meson setup _build --prefix="$HOME/.local"
```

```sh
meson install -C _build
```

Installed: `bin/fp6-settings`, the package and the toolkit's
`phosh_toolkit` under `share/fp6-settings/`, the desktop file, metainfo
and icon, and for [File Access](settings.md#file-access) the command
`bin/fp6-doc-grants` with the user units `fp6-doc-grants.service` and
`.timer` under `share/systemd/user/`; the icon cache and the desktop database of the prefix are
refreshed, without which a running Phosh does not show a new icon.
Update: `git pull --recurse-submodules`, then
`meson install -C _build` again. Remove: `ninja -C _build uninstall`.

The user manager reads units from `~/.local/share/systemd/user`
(`systemd-analyze --user unit-paths`; with `--prefix=/usr` it is
`/usr/share/systemd/user`), so the timer is found without a further
step. It is not enabled by installing: the switch "Daily Clean-Up"
does that. After an update that changed a unit file, once:

```sh
systemctl --user daemon-reload
```

Before removing the app switch "Daily Clean-Up" off, or the enabled
timer's link stays in `~/.config/systemd/user/timers.target.wants/`.

# polkit actions

polkit reads actions only from `/usr/share/polkit-1/actions`, so the
file cannot be installed for one user. Once, as root:

```sh
sudo install -m 644 data/de.nexumia.Fp6Settings.policy /usr/share/polkit-1/actions/
```

A system-wide install (`--prefix=/usr`) does the same with
`-Dpolkit=true`.

# Helper command

The microphone gain needs the helper of this repository, once, as root:

```sh
sudo install -m 755 host/fp6-call-gain /usr/local/sbin/fp6-call-gain
```

Without it the row "Microphone Gain" is insensitive.

# Releases

`.github/workflows/release.yml` uses the toolkit's release workflow
([releases](../../phosh-toolkit/docs/releases.md)) with `release.toml`:
the check *Changelog* on pull requests, a release pull request on
Mondays or by hand (*Actions → Release → Run workflow*) that collects
`changelog.d/` into the metainfo's `<release>` and sets the version in
`meson.build` and `fp6_settings/__init__.py`, and the tag `v<version>`
when it is merged. The workflow's own job *GitHub release* then
publishes the tag with the notes of the metainfo, because no Flatpak
workflow does. There are no screenshots and no built files: the toolkit
takes screenshots from a built Flatpak, and the app is installed from
the source. The release pull request and the tag need the secret
`PUBLISH_TOKEN` (contents and pull requests, read and write, on this
repository). Until the first release the version is 0.0.0.

# Not set up yet

- A package (apk in `nexumia-de/aports`) that installs the app and the
  polkit actions and updates with the system.
- `main` is not protected by a ruleset.
