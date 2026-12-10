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

# Checked

2026-12-10, on the phone: both states are read correctly from the real
files and commands (as the user, no change made). The changes
themselves, the password dialog and the app window on the phone's screen
were **not** checked: they need the administrator password and
interrupt the mobile connection. Checked instead with `DemoHost` in the
tests and by starting the installed app on a Broadway display. The
list layout of Trusted Wi-Fi (same day) was checked the same way.
