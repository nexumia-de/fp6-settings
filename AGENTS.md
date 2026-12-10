@../phosh-toolkit/agents/core.md
@../phosh-toolkit/agents/gtk-app.md

# FP6 Settings

Settings app for one device, a Fairphone 6 under Phosh: a front end for
the phone's own admin commands and services (`fp6-trusted-wlan`,
`fp6-sim`, systemd units; [settings](docs/settings.md)).

- App id `de.nexumia.Fp6Settings`, visible name **FP6 Settings**
  (working name, not yet chosen by the owner), package `fp6_settings`.
- **Not a Flatpak**: the app runs host commands and `pkexec`; it is
  installed with meson
  ([decision](docs/decisions/native-install.md)). The toolkit's Flatpak,
  release and update workflows do not apply; `phosh_toolkit` comes from
  the submodule `toolkit/` at a toolkit tag.
- The logic stays in the phone's commands. A setting here only shows
  their state and runs them; never reimplement what a command does
  ([architecture](docs/architecture.md)).
- Everything that reads or changes the phone goes through
  `fp6_settings/host.py`. Tests and screenshots use
  `fp6_settings/demo.py` (`FP6_SETTINGS_DEMO=1`): never run a command
  as root, switch the SIM or toggle a network in a test or a check on
  the real phone, and never put real network names, operators or
  identifiers into tests, docs or screenshots.
- Adding a setting: [architecture](docs/architecture.md#adding-a-setting).
- Checks: `python3 -m pytest` (needs a display for the widget tests),
  `ruff check .`, `ruff format --check .`, `reuse lint`.
