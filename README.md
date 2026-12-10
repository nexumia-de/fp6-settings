# FP6 Settings

Settings of a Fairphone 6 under [Phosh](https://phosh.mobi/) that
otherwise need a terminal, on one page:

- **Trusted Wi-Fi**: whether the firewall trusts the connected Wi-Fi
  network (SSH, KDE Connect, LocalSend and AusweisApp are reachable only
  on trusted networks), and the other trusted networks.
- **SIM**: which of the two SIMs (eSIM or physical) the modem uses, and
  the mobile network it is on.

The app is a front end for two commands of the phone's own setup,
`/usr/local/sbin/fp6-trusted-wlan` and `/usr/local/bin/fp6-sim`; a
setting whose command is missing is shown as not available. Changes run
the command with `pkexec`, which asks for the administrator password.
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

```sh
python3 -m pytest
```

Knowledge base: [docs/index.md](docs/index.md).

## Support

Development can be supported at <https://liberapay.com/suitably>.

## License

AGPL-3.0-or-later, see [LICENSE](LICENSE) and
[CONTRIBUTING.md](CONTRIBUTING.md).
