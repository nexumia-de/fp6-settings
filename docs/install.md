---
type: Playbook
title: Install
description: Install FP6 Settings for one user or system-wide, add the polkit actions, and what is not set up yet.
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
and icon; the icon cache and the desktop database of the prefix are
refreshed, without which a running Phosh does not show a new icon.
Update: `git pull --recurse-submodules`, then
`meson install -C _build` again. Remove: `ninja -C _build uninstall`.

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

# Not set up yet

- A package (apk in `nexumia-de/aports`) that installs the app and the
  polkit actions and updates with the system.
- The toolkit's release workflow (changelog fragments into the metainfo,
  tags); the fragments in `changelog.d/` wait for it.
- `main` is not protected by a ruleset.
