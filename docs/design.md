---
type: Reference
title: Design
description: Accent colour and page layout of FP6 Settings.
tags: [design, accent]
generated: { by: claude-code/2.1.332, at: 2026-12-17T19:10:00Z }
---

Rules: phosh-toolkit `docs/design.md` and `docs/adaptive-libadwaita.md`.

- **Accent**: steel blue `#4a6fa5` with white text (contrast 5.1:1),
  set in `fp6_settings/style.css` and used in the icon. Chosen as a
  neutral "system" colour; no other nexumia app uses it.
- **Layout**: one scrolling `AdwPreferencesPage` with one group per
  area (Trusted Wi-Fi, SIM, Calls, Backup, Android, Apps); a group or
  row description says what the setting does or what a change costs.
  No navigation yet: with more groups the page becomes a list of areas
  that push a page each on an `AdwNavigationView`.
- **Rows**: a switch for on/off, a choice for values, an activatable
  row with a leading icon for an action ("Repair VoLTE"); an action
  answers with a toast, because nothing else on the page changes. A
  row that opens a dialog ends in a pencil (`document-edit-symbolic`),
  not an arrow, which promises a page (Push Server). A choice gets a
  short subtitle or none; what a change costs goes into the group
  description (Microphone Gain).
- **Texts** say the effect, never a service or package name (the
  document portal, imsd, Waydroid); a toast never shows a command's
  error output, which goes to the log. Single-sentence descriptions and
  subtitles end without a period.
- **Changes** act at once (after the password) and are undone by
  switching back; no confirmation dialogs. A removal, which cannot be
  switched back (a trusted Wi-Fi network), answers with a toast that
  offers Undo; `SettingGroup.start(…, success=…, undo=…)` and
  `toast(text, undo)` carry it.
- **Unavailable** settings stay visible and insensitive with the reason
  in the subtitle.
- Light and dark follow the system; Preferences offer Follow System,
  Light and Dark (`phosh_toolkit.style`).
