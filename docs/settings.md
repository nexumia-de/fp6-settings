---
type: Reference
title: Settings
description: What each setting of FP6 Settings shows, which command and files it uses, and what was checked on the phone.
tags: [wifi, firewall, sim, modem, push, unifiedpush, flatpak, portal]
generated: { by: claude-code/2.1.332, at: 2026-12-22T21:55:00Z }
---

# Trusted Wi-Fi

The phone's firewall drops SSH, KDE Connect, LocalSend and AusweisApp on
Wi-Fi unless the interface is in the nftables set `trusted_wlan`;
`fp6-trusted-wlan` keeps that set in step with a list of trusted
NetworkManager connections.

| | |
|---|---|
| Command | `/usr/local/sbin/fp6-trusted-wlan add [uuid]` (root): trust the connected network or, if the usage text lists `add [uuid]`, the one with that UUID; `remove [uuid]` (root): stop trusting the connected network or the one with that connection UUID |
| State | `/etc/fp6-trusted-wlan.conf` (one connection UUID per line, world-readable) |
| Names | `nmcli -t -f DEVICE,TYPE,CON-UUID device status`, `nmcli -t -f UUID,TYPE,NAME connection show` (saved Wi-Fi networks have type `802-11-wireless`) |

Shown: the trusted networks in the order of the list, the connected one
marked "Connected", each with a button that stops trusting it; below
them a row that adds a network. When the usage text has `add [uuid]`
it is **Trust Network…**: an `AdwAlertDialog` lists the saved Wi-Fi
networks that are not trusted (the connected one first, marked
"Connected", then by name; it scrolls when there are many), and tapping
one closes the dialog and runs `fp6-trusted-wlan add <uuid>`, so
"Office" can be trusted from home (issue #12). The row is hidden when
every saved network is trusted. Otherwise it is **Trust Connected
Network** with the network's name, which runs plain `add` (hidden when
the connected network already is trusted, insensitive without a Wi-Fi
connection). A UUID whose
connection was deleted is shown as "Deleted Network". A change acts
after the password, without confirmation. Removing a network answers
with the toast "Removed “Office”" and **Undo**, which trusts it again
(and asks for the password again): `fp6-trusted-wlan add <uuid>` when
the usage text has `add [uuid]`, otherwise plain `add`, which is right
only for the connected network. With a tool that takes a UUID after
`remove` but not after `add`, removing a network that is not connected
offers no Undo; the toast says "Removed; connect to trust it again",
without the name, which would not fit at 360 px (issues #6, #20).
Plain `add` and `remove` act on whatever network is connected, so
the app asks `nmcli` again right before it runs them: after a change of
network, `remove` gets the UUID if the tool takes one; otherwise nothing
runs and a toast says "First connect to “Home”" (not logged, so
the name stays out of the journal). A change of network while the
password dialog is open is not noticed. Whether the installed tool takes
a UUID after `add` was not checked on the phone (issue #16); the app
only passes one when the usage text says so.

The first version of the command only knew the connected network. The
app reads the usage text (`fp6-trusted-wlan --help` prints it and
changes nothing): without `[uuid]` in it, only the connected network
gets a remove button, and the app never passes a UUID, which that
version would ignore and remove the connected network instead.

# Privacy

What the connected Wi-Fi network and devices nearby learn about the
phone. One setting, and three values that are only shown.

| Row | Change | State |
|---|---|---|
| Send Device Name | `nmcli connection modify uuid <uuid> ipv4.dhcp-send-hostname yes\|no ipv6.dhcp-send-hostname yes\|no` (no password: NetworkManager lets the user change connections) | both properties from `nmcli -t -f … connection show uuid <uuid>`: `1`, `0`, or `-1` for the default in `NetworkManager --print-config`, else yes. On if either protocol sends the name |
| Wi-Fi Address | | `/sys/class/net/<device>/addr_assign_type` is `3` (set by software) and `…/address` has the "locally administered" bit: "A different one for each network"; else "The same one in every network" |
| Found by Other Devices | | `/etc/nftables.d/06_untrusted_out.nft` missing: "In every network"; else whether the connected network is in `/etc/fp6-trusted-wlan.conf` |
| Bluetooth | | `bluetoothctl show` (`Powered`), `bluetoothctl devices Paired` (count only; names and addresses are not kept) |

The switch is the connected network's own setting and acts when the
phone next connects to it; insensitive without a Wi-Fi connection. A
phone set up to send no name by default (a `[connection]` default in
NetworkManager's configuration) shows it off until it is switched on
for a network, e.g. so the router at home lists the phone by name.

Defaults (`nm_config.py`): the first `[connection-…]` section that has
the property and whose `match-device` fits the Wi-Fi device counts, and
`[connection]` last, although `--print-config` prints it first
(NetworkManager 1.52, `src/core/nm-config-data.c`; print order checked
with 1.46). `match-device` by `mac:`, `driver:` and the like, and
`stop-match`, are not understood; such a section is skipped.

`addr_assign_type` `3` alone does not mean a random address: with its
defaults NetworkManager scans with a random one and then sets the
phone's own again. `1` is an address the driver made up at boot, the
same in every network. A fixed `cloned-mac-address` with the locally
administered bit is not told apart from a random one.

`06_untrusted_out.nft` is the outgoing counterpart of the Trusted Wi-Fi
rules: outside trusted Wi-Fi and on mobile data the firewall drops what
the phone sends to announce itself (KDE Connect, mDNS, LLMNR,
LocalSend). The file belongs to the phone's setup; the app only looks
whether it exists, and the Trusted Wi-Fi description then also says
that other devices find the phone only there. It is not shown whether
the firewall has loaded it (reading the rules needs root).

Bluetooth has no setting here (Phosh has the switch); the row is a
reminder that, unlike Wi-Fi, it uses one address everywhere.

# Location

| Row | Change | State |
|---|---|---|
| Fake Location | `~/.local/bin/fp6-fake-location on <stored arguments>` / `off` | user unit `fp6-fake-location.service` active; the arguments from `~/.config/fp6-fake-location/state` (`point LAT LON MIN MAX`, or `route SECONDS` with the points in `…/route`) |
| one switch per app | `flatpak permission-set location location <app> <accuracy> 0` | `flatpak permissions location`: the location portal's table, accuracy `NONE` is off |

The apps are those that asked for the position through the location
portal (Flatpak apps, also the Android apps), by name from their desktop
file; an app that was removed keeps its row under its id. Off writes
`NONE`, so the portal answers for the app without asking again; on
writes the accuracy the app had before it was switched off in this
window, else `EXACT` (what the portal's dialog grants). The portal looks
at the table only when an app starts a location session
(xdg-desktop-portal 1.20.0, `src/location.c`): an app that is getting
the position keeps getting it until it is restarted. The row of programs outside Flatpak (empty app
id) is not shown. Phosh's location switch still turns the position off
for everything.

The fake location switch only repeats the last `fp6-fake-location on`:
a position is set in a terminal once, the switch is insensitive before
that. On makes the tool switch the real sources off and restart the
location service; apps using the position should be restarted.

# File Access

A file or folder picked in an app's file chooser stays readable and
writable for that app for good: the document portal stores every grant
(xdg-desktop-portal 1.22.1 has no setting for it). `fp6-doc-grants`
lists the grants and removes them; the app shows its list and runs it.

| Row | Change | State |
|---|---|---|
| Daily Clean-Up | `systemctl --user enable --now` / `disable --now fp6-doc-grants.timer` | unit active |
| Files and Folders, unfolded: one row per file or folder | pin button: `fp6-doc-grants keep <id>` / `unkeep <id>`; bin button, after a question: `fp6-doc-grants remove <id>` | `fp6-doc-grants list` |

`fp6-doc-grants` is part of this repository (`host/fp6-doc-grants`) and
is installed with the app, like its two user units
([install](install.md)); it runs as the user and also works from a
terminal.

| Command | |
|---|---|
| `list` | one line for each grant and app, tab separated: id, app id (empty for a grant without an app), kept `0`/`1`, app running `0`/`1`, path |
| `clean [--dry-run]` | removes every grant that is not kept and none of whose apps runs; prints the removed ids and `removed <n>` (`would remove <n>`) |
| `remove <id>` | removes one grant now, also a kept one or one in use; a kept one is no longer kept, also not when it is picked again |
| `keep <id>`, `unkeep <id>` | leaves the grant out of `clean`, or not |

It reads `flatpak documents --columns=id,application,origin` and
`flatpak ps --columns=application`, and removes with `flatpak
document-unexport --doc-id <id>`, which asks the running portal. It
never uses `flatpak permission-remove`, which changes the stored table
behind the portal's back.

What `clean` leaves alone, and why:

- **Apps that run.** A grant that is removed while the app has the file
  open breaks that use. An app counts as running while `flatpak ps`
  lists it.
- **Kept grants.** Some apps store the path and open it again later (a
  download folder, a folder that is watched); without the grant that
  fails, often without a message. Kept grants are lines
  `app id<TAB>path` in `~/.config/fp6-doc-grants/keep`
  (`$XDG_CONFIG_HOME`), not ids, because the same folder picked again
  gets a new id. A grant of several apps is kept for all of them.
  `keep`, `unkeep` and `remove` change the file one at a time: a run
  waits about ten seconds for the directory `keep.lock` beside it and
  then gives up. A `keep.lock` left by a run that was killed has to be
  removed by hand.
- **Paths with a tab or a line break.** flatpak prints paths as they
  are, so such a line cannot be read safely: it and the grant before it
  are left out of every subcommand, with a note on stderr. They can only
  be removed with `flatpak document-unexport`. The rest of such a line
  can be made to look like a grant, for which it needs the id of a real
  one; an id that begins two lines is therefore left out with all its
  grants and the grant before each of the two lines. Not caught: a rest
  that looks like a further app of the cut-off grant, which only adds
  an app to it.

Without flatpak, or when the portal or `flatpak ps` does not answer, the
command removes nothing and ends with status 1. The same holds for
every subcommand

- without `XDG_RUNTIME_DIR` (a shell from `su` or cron): `flatpak ps`
  then lists no app and still ends with status 0, seen on the phone
  with flatpak 1.18.6, so the grants of running apps would go;
- when the keep file is there but cannot be read or is not a file:
  taking that for "nothing is kept" would remove the kept grants.

A grant that cannot be removed does not stop `clean`; the status is 1
then.

`fp6-doc-grants.timer` runs `fp6-doc-grants clean` once a day at a
random time within an hour after midnight, or after the next login when
the phone was off (`Persistent=true`), at the lowest priority.
Installing does not enable it; the switch does.

In the window the switch is in the group and the grants below it in
the expander row "Files and Folders", which says how many there are and
is folded at first, so that many files do not push the other settings
down the page. A row has the file name as title and below it the names
of its apps ("No app" for a grant without one), its folder with the
home directory as `~`, which tells two files of the same name apart,
and "In use" while one of its apps runs. The pin button keeps the
grant. A grant that is removed cannot be given back from here, so there
is no Undo and the bin button asks first ("Remove Access?"): the
question names the apps and says when the app runs and when the pin
goes with it. The app gets the file back when it is picked again.

# SIM

The modem uses one physical slot at a time. `fp6-sim` switches the slot,
stores it for the next boot and restarts ModemManager (for the eSIM also
the data connection and the IMS service).

| | |
|---|---|
| Command | `/usr/local/bin/fp6-sim esim` / `physical` (root) |
| State | `/etc/fp6-sim-slot` (`1` physical, `2` eSIM; without the file: 2) |
| Network | `mmcli -m any -J`: operator name, access technologies, state |

Shown: the active SIM as a choice, and below it, in its own list, one
line about the mobile network. Only those three values are read from the modem's output,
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
| Status | | shown only while `fp6-backup.service` is activating: "Running…" |
| Banner | | `fp6-backup.service` failed: "The last backup failed" with **Back Up Now**; `fp6-backup.timer` not active: "The daily backup is switched off" |
| Back Up Now | `systemctl start --no-block fp6-backup.service` (root) | insensitive while a backup runs |

The start returns at once; the backup runs for minutes and needs the
home network or the tunnel to the backup server. A failure shows in
the banner at the next reload. Back Up Now is in its own list below the
values; Repair VoLTE, Restart Push Service and Repair App Start are in
the Troubleshooting group at the end of the page
([design](design.md)).

# Android

| Row | Change |
|---|---|
| Android Running | `systemctl start` / `stop waydroid-container.service` (root) |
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

The texts in the window say the effect, not these services (design
rule P6, issue #7): "Android Running", "Repair App Start" with "Helps
when installed apps do not start", toasts such as "Calls repaired" and
"Could not change the call audio". A failed server change shows
push's own sentence when the app found the reason ("This is not an ntfy
server", "The server cannot be reached", …); anything else, such as
busctl's stderr, goes to the log and the toast says "Could not change
the push server".

# Push

Apps get push notifications through one UnifiedPush distributor,
KUnifiedPush (Alpine package `kunifiedpush`, user unit
`kunifiedpush-distributor.service`, bus name
`org.unifiedpush.Distributor.kde`). Apps only register with it; the push
server is chosen once, in the distributor. Its own UI is the Plasma
settings module `kcm_push_notifications` (`kcmshell6
kcm_push_notifications`), which is not in Phosh's app grid.

| Row | Change | State |
|---|---|---|
| Banner | | management interface `status`: without an answer "The push service is not running" with **Restart**; 3 "Push notifications are not connected"; 4 "The push server refused the login" and 5 "No push server is set up", both with **Change Server** while the server can be changed; 0–2 nothing. The raw `errorMessage` goes to the log |
| Push Server | without unit and answer: insensitive, "Instant notifications are not available on this system"; dialog (a pencil, not an arrow: it opens no page) → `setPushProvider("Ntfy", {Url, AuthMethod: None})` | `pushProviderId`, `pushProviderConfiguration(<id>)["Url"]` |
| Apps Using Push | | `registeredClients`: name from the app's desktop file (else the service name), the description as subtitle |
| Restart Push Service | `systemctl --user restart kunifiedpush-distributor.service` | unit loaded |

The management interface is `org.kde.kunifiedpush.Management` on
`/Management`, called with `busctl --user --json=short call`. Statuses
(`KUnifiedPush::DistributorStatus`): 0 unknown, 1 idle (no app
registered), 2 connected, 3 no network, 4 authentication error, 5 no
setup. `registeredClients` returns (token, service name, description);
the token is dropped at once, endpoints are never read. The description
is the app's own text, e.g. the account it registered for; it is shown
in the UI only, never logged.

**Changing the server** ([decision](decisions/push-server-via-management.md)):
the address is normalised (`https://` added, trailing `/` removed) and
checked: `GET <url>/v1/health` must answer `{"healthy": true}`.
Presets: `https://unifiedpush.kde.org` (KUnifiedPush's default) and
`https://ntfy.sh` (rate-limited, the KCM warns about large Matrix
servers); any other ntfy server can be typed in. Then
`setPushProvider` (no reply), the call the KCM makes. The distributor
stores the values in `~/.config/KDE/kunifiedpush-distributor.conf`,
unregisters every app from the old server, disconnects, switches,
reconnects and registers every app again; each app receives
`NewEndpoint` with an address on the new server. Nuntius then updates
its Matrix pusher. `AuthMethod=None` keeps a login of the old server
from going to the new one; ntfy servers that need a login are not
offered (set them in the KCM or the file). The same address in another
spelling sends nothing (a change would re-register every app). Gotify,
NextPush and Autopush need tokens or a Nextcloud login: shown, not
offered.

**Without the running distributor** the rows come from the files
(`~/.config/KDE/kunifiedpush-distributor.conf` key by key over
`/etc/xdg/KDE/kunifiedpush-distributor.conf`, QSettings INI: provider
`[PushProvider] Type`, `[<provider>] Url`, apps from `[Clients] Tokens`
and a `[<token>]` section each with `ServiceName` and `Description`).
The server cannot be changed then: written into the file, the apps
would keep endpoints on the old server.

The restart is there because the distributor does not reconnect after a
network change ([KDE 528275](https://bugs.kde.org/show_bug.cgi?id=528275)).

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

Push (2026-12-16): read on the phone as the user, through the real
management interface: status, server and the one registered app with
its name from its desktop file; no change made to the owner's
distributor. The change was tested against a second distributor on a
private D-Bus daemon with a temporary config directory (not
`dbus-run-session`) and a fake app registered through
`org.unifiedpush.Distributor1.Register`: after `set_server` the
distributor wrote the new `Url` and `AuthMethod=None`, stayed connected,
and the app received `NewEndpoint` first with an empty address, then
with one on the new server. An address that answers HTTP 404 or no ntfy
health is refused. Not checked: the change with Nuntius on the owner's
distributor.

Privacy and Location (2026-12-20): both states read on the phone as the
user (connected network, address kind, name setting, filter file,
Bluetooth; twelve apps in the portal's table, the stored fake position).
No change was made on the phone, so **not verified** there: the name
switch on a real connection (`nmcli general permissions` says
`settings.modify.system: yes`, so no password is expected), an app
switch against the real portal table, and the fake location switch.
The `nmcli` value spellings (`yes`/`no`, shown as `1`/`0`/`-1`) were
checked with `nmcli --offline` (NetworkManager 1.58). Window checked at
360×720 with `DemoHost` in a headless cage. Changed in review on
2026-12-22 and not run on the phone since: reading both name properties
with `nmcli -t -f`, the order of NetworkManager's sections, and the
locally administered bit of the Wi-Fi address.

File Access (2027-01-02): on the phone as the user, `fp6-doc-grants
list` and `clean --dry-run` against the real portal (three grants, each
line with five fields; BusyBox ash, flatpak 1.18.6). Nothing was removed
or kept there and the timer was not installed or enabled, so **not
verified** on the phone: `remove`, a real `clean`, `keep`, and the
switch. Those were tested against a fake `flatpak` with BusyBox ash and
with bash, as were the keep file that cannot be read, the missing
`XDG_RUNTIME_DIR`, eight `keep` runs side by side and the line break
followed by a line like a grant. Read in the sources, not seen on the phone: a grant of
several apps is printed as one line with id and path and one more line
for each further app with both empty, a grant without an app has an
empty app column, an empty list is the line "No documents found"
(flatpak 1.18.6, `app/flatpak-builtins-document-list.c`); ids are made
of letters, digits and `_` (xdg-desktop-portal 1.22.1,
`xdp_generate_token`). The unit files passed `systemd-analyze --user
verify`; the group's narrowest width was measured with `DemoHost` (122
px unfolded with a long file name), no screenshot was taken. The pin
and bin buttons measure 34 px, like the bin of Trusted Wi-Fi.
