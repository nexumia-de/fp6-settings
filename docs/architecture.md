---
type: Reference
title: Architecture
description: How FP6 Settings shows and changes settings through the phone's own commands: host layer, pkexec, demo mode, reload, and how to add a setting.
tags: [architecture, polkit, testing]
generated: { by: claude-code/2.1.332, at: 2026-12-10T20:01:00Z }
---

# Principle

The phone's settings are changed by its own commands
(`fp6-trusted-wlan`, `fp6-sim`), which also work from a terminal and at
boot. The app adds no logic of its own: a setting reads the state the
command keeps, shows it, and runs the command for a change. Terminal and
app can therefore never disagree, and a system update cannot break the
app through an internal interface.

# Modules

| File | Job |
|---|---|
| `host.py` | `Host`: run a command as the user (`run`), as root through `pkexec` (`run_as_root`), read a file, test for a program. Output is parsed in the `C` locale. Never raises for a failing command; returns `Result(code, out, err)`. |
| `demo.py` | `DemoHost`: the same interface with invented data, changes kept in memory. |
| `wifi.py`, `sim.py` | One setting each, no GTK: parse functions, `load(host)` returning a `State`, and the change (`set_trusted`, `switch`). |
| `wifi_group.py`, `sim_group.py` | The `AdwPreferencesGroup` of a setting: `show(state)` and the handler that runs the change in a worker (`phosh_toolkit.tasks`). |
| `window.py` | One page with the groups; loads all states in a worker. |
| `preferences.py` | The app's own preferences (style), `phosh_toolkit.settings.JsonStore`. |
| `main.py` | `Adw.Application`: actions, About, Report a Problem (`phosh_toolkit.feedback`). |

# Changes as root

`Host.run_as_root` runs `pkexec <absolute path> <argument>`. polkit asks
for the administrator password; who may authenticate is the system's
policy, the app gets no rights of its own. Exit status 126 means the
dialog was dismissed: the row goes back without a message. Any other
failure shows a toast and the row goes back to the real state, because
the group reloads after every change, successful or not.

With `data/de.nexumia.Fp6Settings.policy` installed
([install](install.md)), the dialog names the action ("… to switch the
active SIM"); without it pkexec shows its generic text. The policy
matches on the command's path, so it also applies to the command run
with `pkexec` from a terminal.

# Reload

The window reads all states when it opens, when it becomes the active
window again (the network may have changed in the Wi-Fi settings) and
after every change. A reload asked for while one runs is repeated once
afterwards. While a change runs, its group ignores reloads, so the row
stays insensitive until the command has ended (the password dialog makes
the window inactive and active again).

# Demo mode

`FP6_SETTINGS_DEMO=1` makes the app use `DemoHost`. Tests, CI's start
check and screenshots use it; it answers the same commands with the same
output formats, so the parse functions run. Nothing in tests, docs or
screenshots comes from a real phone.

# Adding a setting

1. A module without GTK: paths of the command and its files, parse
   functions, `State`, `load(host)`, the change through
   `host.run_as_root`. Extend `DemoHost` with the command's answers.
2. A group module with `show(state)` and the `_busy` guard as in
   `wifi_group.py`; where setting a widget emits its change signal, also
   the `_showing` guard as in `sim_group.py`.
3. Add both to `window.py` (`State`, `load`, the page) and the files to
   `meson.build`.
4. An action in `data/de.nexumia.Fp6Settings.policy` for the command's
   path.
5. Tests for the parse functions and the group; a section in
   [settings](settings.md); a changelog fragment.

A setting that is only a GSettings key or a sysfs value needs no app:
Phosh Mobile Settings shows such "tweaks" from a YAML file
(`/usr/share/postmarketos-tweaks/`).
