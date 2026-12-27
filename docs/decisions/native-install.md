---
type: Decision Record
title: Native install instead of Flatpak
description: FP6 Settings is installed with meson on the host, not shipped as a Flatpak like the other nexumia apps, because it runs host commands and pkexec.
tags: [decision, flatpak, distribution]
generated: { by: claude-code/2.1.332, at: 2026-12-10T20:01:00Z }
---

# Status

Proposed (2026-12-10) by the agent that wrote the app; not yet confirmed
by the owner.

# Context

The toolkit's rule is that apps ship as Flatpak. FP6 Settings exists to
run commands of the host (`nmcli`, `mmcli`, `fp6-*`) and to run them as
root with `pkexec`. From a Flatpak that needs
`--talk-name=org.freedesktop.Flatpak` (`flatpak-spawn --host`), a
complete sandbox escape. The toolkit's Flatpak workflow runs Flathub's
linter, which rejects that permission, and has one hard-coded
exception only. A Flatpak also cannot install polkit actions.

# Decision

- The app is a normal host application, installed with meson
  ([install](../install.md)); a package in `nexumia-de/aports` is the
  intended way to ship it.
- `phosh_toolkit` comes from the submodule `toolkit/` at a toolkit tag
  and is installed into the app's own directory, so it cannot collide
  with another app's copy.
- Of the toolkit, the app uses the agent rules, the shared package
  (feedback, style, tasks, settings, release notes, test helpers) and
  the metadata rules, and since 2026-12-27 the release workflow without
  screenshots ([install](../install.md#releases)); not the Flatpak and
  update workflows.

# Consequences

- No sandbox to maintain permissions for; the app has the user's rights
  and gets root only through polkit.
- No automatic builds or updates through the shared Flatpak repository
  until the package exists.
- The app is not in GNOME Software's nexumia remote.
