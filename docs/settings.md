---
type: Reference
title: Settings
description: What each setting of FP6 Settings shows, which command and files it uses, and what was checked on the phone.
tags: [wifi, firewall, sim, modem]
generated: { by: claude-code/2.1.332, at: 2026-12-10T20:01:00Z }
---

# Trusted Wi-Fi

The phone's firewall drops SSH, KDE Connect, LocalSend and AusweisApp on
Wi-Fi unless the interface is in the nftables set `trusted_wlan`;
`fp6-trusted-wlan` keeps that set in step with a list of trusted
NetworkManager connections.

| | |
|---|---|
| Command | `/usr/local/sbin/fp6-trusted-wlan add` (root): trust the connected network; `remove [uuid]` (root): stop trusting the connected network or the one with that connection UUID |
| State | `/etc/fp6-trusted-wlan.conf` (one connection UUID per line, world-readable) |
| Names | `nmcli -t -f DEVICE,TYPE,CON-UUID device status`, `nmcli -t -f UUID,NAME connection show` |

Shown: the trusted networks in the order of the list, the connected one
marked "Connected", each with a button that stops trusting it; below
them a row that trusts the connected network (hidden when it already is
trusted, insensitive without a Wi-Fi connection). A UUID whose
connection was deleted is shown as "Deleted Network". A change acts
after the password; there is no confirmation and no undo toast, because
undoing would ask for the password again.

The first version of the command only knew the connected network. The
app reads the usage text (`fp6-trusted-wlan --help` prints it and
changes nothing): without `[uuid]` in it, only the connected network
gets a remove button, and the app never passes a UUID, which that
version would ignore and remove the connected network instead.

# SIM

The modem uses one physical slot at a time. `fp6-sim` switches the slot,
stores it for the next boot and restarts ModemManager (for the eSIM also
the data connection and the IMS service).

| | |
|---|---|
| Command | `/usr/local/bin/fp6-sim esim` / `physical` (root) |
| State | `/etc/fp6-sim-slot` (`1` physical, `2` eSIM; without the file: 2) |
| Network | `mmcli -m any -J`: operator name, access technologies, state |

Shown: the active SIM as a choice, and one line about the mobile
network. Only those three values are read from the modem's output,
which also holds numbers and identifiers.

Switching interrupts calls and mobile data until the modem is back; the
network line is current again when the window is next reloaded.

# Calls

| Row | Change | State |
|---|---|---|
| Repair VoLTE | `systemctl restart imsd.service` (root) | unit loaded |
| Earpiece for Calls | `systemctl --user enable --now` / `disable --now earpiece-router.service` | unit active |
| Microphone Gain | `/usr/local/sbin/fp6-call-gain <1-10>` (root): writes `GAIN=` in `/etc/imsd.env`, keeps the other lines, restarts imsd | `GAIN=` in `/etc/imsd.env` (world-readable); 10 without it |

imsd is the VoLTE service; after mobile data was switched off and on it
can lose its registration, and a restart brings calls over 4G back.
Calls fail for a few seconds during a restart. The earpiece router is
the user service that moves call audio from the speaker to the earpiece.
The gain is the factor imsd multiplies the microphone signal with; 10
overdrives some headsets.

`fp6-call-gain` is part of this repository (`host/fp6-call-gain`,
[install](install.md)); the other commands belong to the phone's setup.

# Backup

| Row | Change | State |
|---|---|---|
| Last Successful Backup | | modification time of `/var/lib/fp6-backup/last-success` |
| Status | | `fp6-backup.service` activating: "Running…"; failed: "The last run failed"; `fp6-backup.timer` not active: "The daily backup is switched off"; else "Runs daily" |
| Back Up Now | `systemctl start --no-block fp6-backup.service` (root) | insensitive while a backup runs |

The start returns at once; the backup runs for minutes and needs the
home network or the tunnel to the backup server. Its result shows in
Status at the next reload.

# Android

| Row | Change |
|---|---|
| Container Running | `systemctl start` / `stop waydroid-container.service` (root) |
| Start at Boot | `systemctl enable` / `disable waydroid-container.service` (root) |

The two are independent: stopping does not disable, enabling does not
start.

# Apps

| Row | Change |
|---|---|
| Daily App Updates | `systemctl --user enable --now` / `disable --now nexumia-apps-update.timer` |
| Repair App Start | `systemctl --user restart xdg-document-portal.service` |

Flatpak apps do not start when the document portal's mount is gone; a
restart of the portal brings it back.

# Units and the password

State of every unit: `systemctl [--user] show <unit> -p LoadState -p
ActiveState -p UnitFileState`. A unit that is not loaded makes its rows
insensitive with the reason in the subtitle. Changes of system units
run plain `systemctl`: systemd asks polkit, which shows the password
dialog with systemd's own text. A dismissed dialog is recognised by
"Access denied" in systemctl's error (**not verified on the phone**, see
below); then no message is shown.

# Checked

2026-12-10, on the phone: both states are read correctly from the real
files and commands (as the user, no change made). The changes
themselves, the password dialog and the app window on the phone's screen
were **not** checked: they need the administrator password and
interrupt the mobile connection. Checked instead with `DemoHost` in the
tests and by starting the installed app on a Broadway display. The
list layout of Trusted Wi-Fi (same day) was checked the same way.

Calls, Backup, Android and Apps (same day): the states are read
correctly on the phone as the user. No change was made on the phone, so
these are **not verified** there: that plain `systemctl` from the app
brings up the password dialog, the "Access denied" text after
dismissing it, and `fp6-call-gain` with the real imsd (tested against a
temporary file only).
