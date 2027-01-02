---
type: Reference
title: Architecture
description: How FP6 Settings shows and changes settings through the phone's own commands: host layer, pkexec, demo mode, reload, and how to add a setting.
tags: [architecture, polkit, testing]
generated: { by: claude-code/2.1.357, at: 2026-12-23T16:10:00Z }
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
| `host.py` | `Host`: run a command as the user (`run`), as root through `pkexec` (`run_as_root`), read a file, test for a program, an HTTP GET (`http_get`), the name of an app from its desktop file (`app_name`). Output is parsed in the `C` locale. Never raises for a failing command; returns `Result(code, out, err)`. |
| `demo.py` | `DemoHost`: the same interface with invented data, changes kept in memory. |
| `wifi.py`, `sim.py` | One setting each, no GTK: parse functions, `load(host)` returning a `State`, and the change (`set_trusted`, `switch`). |
| `units.py` | systemd units, system and user: `query` (loaded, active, activating, failed, enabled) and `change` with `systemctl`. |
| `calls.py`, `backup.py`, `android.py`, `apps.py` | Settings that are units and files, same shape as `wifi.py`. |
| `privacy.py`, `location.py` | Settings that are other programs' own state: NetworkManager's connection setting, the location portal's permission table (`flatpak permissions`), `fp6-fake-location`; changed as the user, no pkexec. |
| `grants.py` | File access: the document portal's grants from `fp6-doc-grants list`, kept and removed with that command as the user, and the user timer of its daily clean-up. |
| `host/` | Commands of this repository that the settings run: `fp6-call-gain` (root, installed by hand), `fp6-doc-grants` (user, installed with the app). POSIX sh, also for BusyBox. |
| `nm_config.py` | Defaults for connections from `NetworkManager --print-config`: order of the sections, `match-device`. |
| `push.py`, `push_config.py` | The push distributor: state, server and apps from its D-Bus management interface (`busctl`), or from its config files when it does not run; the server change. |
| `group.py` | `SettingGroup`: `show(state)` calls the subclass's `update`, `start(change, …)` runs a change in a worker (`phosh_toolkit.tasks`), toasts and asks for a reload; `values()` (an untitled group below), `repairs` (rows for Troubleshooting), `problem` (a `Problem` for the banner), `open_dialog(dialog)` (shows it and lets go of it when it closes); row helpers. |
| `*_group.py` | The `AdwPreferencesGroup` of a setting: rows and `update(state)`. |
| `*_dialog.py` | An `AdwAlertDialog` a group opens: `push_server_dialog.py` (push server), `wifi_dialog.py` (pick a saved Wi-Fi network to trust). |
| `window.py` | One scrolling page with the groups listed in `SETTINGS` (and their `parts`), the Troubleshooting group and the banner with the first problem; loads all states in a worker; frees closed dialogs ([below](#closed-dialogs)). |
| `preferences.py` | The app's own preferences (style), `phosh_toolkit.settings.JsonStore`. |
| `main.py` | `Adw.Application`: actions, About, Report a Problem (`phosh_toolkit.feedback`). |

# Changes as root

Two ways, both ending in polkit's password dialog; who may authenticate
is the system's policy, the app gets no rights of its own.

- **A command**: `Host.run_as_root` runs `pkexec <absolute path>
  <argument>`. With `data/de.nexumia.Fp6Settings.policy` installed
  ([install](install.md)) the dialog names the action ("… to switch the
  active SIM"); without it pkexec shows its generic text. The policy
  matches on the command's path, so it also applies to the command run
  with `pkexec` from a terminal.
- **A system unit**: plain `systemctl` (`units.change`); systemd asks
  polkit itself and the dialog says "… to restart 'imsd.service'".

`Result.dismissed` is true when the dialog was closed (pkexec's status
126, or "Access denied" from systemctl): the rows go back without a
message. Any other failure shows a toast. The group reloads after every
change, successful or not, so the rows show the real state.

# Reload

The window reads all states when it opens, when it becomes the active
window again (the network may have changed in the Wi-Fi settings) and
after every change. A reload asked for while one runs is repeated once
afterwards. While a change runs, its group is insensitive and ignores
reloads until the command has ended (the password dialog makes the
window inactive and active again).

# Closed dialogs

A closed dialog would stay in memory until the app quits, because its
rows' handlers refer to it
([closed pages](https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/closed-pages.md)).
The window's `closing.Closer` empties the app's dialogs once they are
closed, and a group opens its dialog with `open_dialog()`, which holds
it only while it is open. A new dialog gets a line in
`tests/test_closed_dialogs_ui.py`.

No late answer touches a dialog: changes and reloads end in the groups
and the window, and a dialog hands over the address or network before it
is emptied. One that waits for an answer while it is open asks
`closing.closed(self)` first.

# Demo mode

`FP6_SETTINGS_DEMO=1` makes the app use `DemoHost`. Tests, CI's start
check and screenshots use it; it answers the same commands with the same
output formats, so the parse functions run. Nothing in tests, docs or
screenshots comes from a real phone.

# Adding a setting

1. A module without GTK: paths of the command and its files, parse
   functions, `State`, `load(host)`, the change through
   `host.run_as_root`. Extend `DemoHost` with the command's answers.
2. A group module: a `SettingGroup` subclass with the rows and
   `update(state)`; handlers call `self.start(change, …, failure=…)`.
3. Add both to `SETTINGS` and `State` in `window.py`, and the files to
   `meson.build`.
4. For a command run with pkexec: an action in
   `data/de.nexumia.Fp6Settings.policy` for its path.
5. Tests for the parse functions and the group; a section in
   [settings](settings.md); a changelog fragment.

A setting that is only a GSettings key or a sysfs value needs no app:
Phosh Mobile Settings shows such "tweaks" from a YAML file
(`/usr/share/postmarketos-tweaks/`).
