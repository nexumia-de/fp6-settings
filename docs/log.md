# Directory Update Log

## 2026-12-10
* **Creation**: first version of the app and of this bundle: [Architecture](architecture.md), [Settings](settings.md) (Trusted Wi-Fi, SIM), [Install](install.md), [Design](design.md), [Dependencies](dependencies.md), decision [Native install instead of Flatpak](decisions/native-install.md). Checked: 27 tests (parse functions, groups and window with `DemoHost` on a Broadway display), `ruff`, metadata validation, meson install into a scratch prefix and a start of the installed app in demo mode with Preferences, About and Report a Problem opened; the real states read on the phone as the user. Not checked: changes as root, the password dialog, the window on the phone's screen, a screenshot at 360×720 (no Playwright on the phone).
