---
okf_version: "0.2"
---

# FP6 Settings knowledge bundle

[Open Knowledge Format](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md)
(OKF v0.2): one file per concept, YAML frontmatter, plain markdown
links. Change history: one file per entry in [log.d/](log.d/), entries
until 2026-12-22 in [log.md](log.md). Shared knowledge (UI rules, design,
feedback) is in phosh-toolkit's `docs/`.

# Concepts

* [Architecture](architecture.md) - Front end over the phone's commands: host layer, pkexec, demo mode, reload, and how to add a setting.
* [Settings](settings.md) - What each setting shows (Trusted Wi-Fi, Privacy, Location, File Access, SIM, Calls, Push, Backup, Android, Apps), which command, unit and files it uses and what was checked.
* [Install](install.md) - Install for one user or system-wide, the polkit actions, how releases are made, and what is not set up yet (packaging).
* [Design](design.md) - Accent colour and the page layout.
* [Dependencies](dependencies.md) - What the app needs at run time and the pinned toolkit tag.

# Decision records

* [Decisions](decisions/index.md) - Why the app is installed natively instead of as a Flatpak, and why the push server is changed only through the distributor's management interface.
