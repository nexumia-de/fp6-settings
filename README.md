# FP6 Settings

Settings of a Fairphone 6 under [Phosh](https://phosh.mobi/) that
otherwise need a terminal, on one page:

- **Trusted Wi-Fi**: the Wi-Fi networks the firewall trusts (SSH, KDE
  Connect, LocalSend and AusweisApp are reachable only on those); trust
  the connected network or stop trusting one.
- **Privacy**: whether the connected Wi-Fi network is told the phone's
  name, and what the network and devices nearby learn about the phone
  (Wi-Fi address, announcements, Bluetooth).
- **Location**: which apps may read the position, and a fake position
  for all of them.
- **File Access**: the files and folders that stay open to the apps
  they were picked in; keep or remove one, and a daily clean-up of the
  rest.
- **SIM**: which of the two SIMs (eSIM or physical) the modem uses, and
  the mobile network it is on.
- **Calls**: restart the VoLTE service when calls over 4G stopped
  working, send call audio to the earpiece, set the microphone gain.
- **Push**: the push service apps get notifications through
  (KUnifiedPush), its server and the apps using it; change the server.
- **Backup**: when the last backup succeeded, how the last run went,
  and start one now.
- **Android**: run the Waydroid container now and at boot.
- **Apps**: the daily update of the nexumia apps, and a restart of the
  document portal when Flatpak apps do not start.

The app is a front end for commands and services of the phone's own
setup (`fp6-trusted-wlan`, `fp6-sim`, imsd, KUnifiedPush,
`fp6-backup.service`, Waydroid, …); a setting whose command or service
is missing is shown as not available. Changes of the system ask for the administrator
password through polkit.
How it works: [docs/architecture.md](docs/architecture.md).

Built with [phosh-toolkit](https://github.com/nexumia-de/phosh-toolkit)
(GTK4, libadwaita, Python).

## Install

Needs Python 3.12+, PyGObject, GTK 4, libadwaita 1.5+, libsoup 3,
libsecret, meson and polkit (`pkexec`).

```sh
git clone --recurse-submodules https://github.com/nexumia-de/fp6-settings.git
```

For one user, without root:

```sh
meson setup _build --prefix="$HOME/.local"
```

```sh
meson install -C _build
```

The password dialog then shows pkexec's generic text. A system-wide
install can add the app's own polkit actions with `-Dpolkit=true`
([docs/install.md](docs/install.md)).

## Development

Run from the source tree, with invented data instead of the phone's:

```sh
FP6_SETTINGS_DEMO=1 PYTHONPATH=toolkit/lib python3 -m fp6_settings
```

Before every push, the tests and the lint that CI runs (`test` or `lint`
as argument runs one of them, further arguments after `test` go to
pytest):

```sh
scripts/check.sh
```

It installs missing apt packages and runs the app and its tests through
the toolkit's `toolkit/scripts/test-session.sh`, with their own session
bus, virtual display and runtime directory, apart from a desktop session
you work in. Without apt, as on the phone, install the packages
yourself; the app and its tests then open on the session's display.

Knowledge base: [docs/index.md](docs/index.md).

## Support

Development can be supported at <https://liberapay.com/suitably>.

## License

AGPL-3.0-or-later, see [LICENSE](LICENSE) and
[CONTRIBUTING.md](CONTRIBUTING.md).
