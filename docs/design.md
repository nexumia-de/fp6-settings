---
type: Reference
title: Design
description: Accent colour and page layout of FP6 Settings.
tags: [design, accent]
generated: { by: claude-code/2.1.332, at: 2026-12-22T21:55:00Z }
---

Rules: phosh-toolkit `docs/design.md` and `docs/adaptive-libadwaita.md`.

- **Accent**: steel blue `#4a6fa5` with white text (contrast 5.1:1),
  set in `fp6_settings/style.css` and used in the icon. Chosen as a
  neutral "system" colour; no other nexumia app uses it.
- **Layout**: one scrolling `AdwPreferencesPage` with one group per
  area (Trusted Wi-Fi, Privacy, Location, File Access, SIM, Calls,
  Push, Backup, Android, Apps) and a
  Troubleshooting group at the end; a group or row description says
  what the setting does or what a change costs. One kind of row per
  boxed list (P2): an area's settings in its titled group, its
  read-only values (Mobile Network, Apps Using Push), its one action
  (Back Up Now) or its list (the files of File Access in one expander
  row, folded at first because the list has no limit; each file with a
  button to pin and one to remove it) in an untitled group right
  below (`SettingGroup.values()`).
  Within a group the rows people change come first (P10).
- **Troubleshooting**: the repair actions (Repair VoLTE, Restart Push
  Service, Repair App Start) sit together in the last group, each with
  its "Helps when … stopped working" subtitle, so a healthy page starts
  with settings (P5). A group hands them over in `repairs`.
- **Problems** show in one `AdwBanner` under the header bar, never as a
  row value (P4): the first `problem` of the groups in page order, with
  at most one button ("The push service is not running" / Restart,
  "The push server refused the login" / Change Server, "The last
  backup failed" / Back Up Now, "The daily backup is switched off").
  Service states that are fine (push connected, backup runs daily) are
  not shown (P5); Backup Status shows only while a backup runs.
  No navigation yet: with more groups the page becomes a list of areas
  that push a page each on an `AdwNavigationView`.
- **Rows**: a switch for on/off, a choice for values, an activatable
  row with a leading icon for an action ("Back Up Now"); an action
  answers with a toast, because nothing else on the page changes. A
  row that opens a dialog ends in a pencil (`document-edit-symbolic`),
  not an arrow, which promises a page (Push Server). A choice gets a
  short subtitle or none; what a change costs goes into the group
  description (Microphone Gain).
- **Texts** say the effect, never a service or package name (the
  document portal, imsd, Waydroid); a toast never shows a command's
  error output, which goes to the log. A toast is one line and is cut
  off at the end: at 360 px about 35 characters fit (266 px), beside
  Undo about 25 (192 px), so a fixed text stays below that and a name
  comes last or is left out ("Removed “Office”"). Single-sentence descriptions and
  subtitles end without a period.
- **Changes** act at once (after the password) and are undone by
  switching back; no confirmation dialogs. A removal, which cannot be
  switched back (a trusted Wi-Fi network), answers with a toast that
  offers Undo; `SettingGroup.start(…, success=…, undo=…)` and
  `toast(text, undo)` carry it. Where the app cannot undo it (file
  access, which only the other app's file chooser gives back), it asks
  first with an `AdwAlertDialog` whose destructive answer is the
  action ("Remove Access?"), the only confirmation in the app.
- **Unavailable** settings stay visible and insensitive with the reason
  in the subtitle.
- Light and dark follow the system; Preferences offer Follow System,
  Light and Dark (`phosh_toolkit.style`).
