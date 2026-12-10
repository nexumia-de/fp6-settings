---
type: Reference
title: Design
description: Accent colour and page layout of FP6 Settings.
tags: [design, accent]
generated: { by: claude-code/2.1.332, at: 2026-12-10T20:01:00Z }
---

Rules: phosh-toolkit `docs/design.md` and `docs/adaptive-libadwaita.md`.

- **Accent**: steel blue `#4a6fa5` with white text (contrast 5.1:1),
  set in `fp6_settings/style.css` and used in the icon. Chosen as a
  neutral "system" colour; no other nexumia app uses it.
- **Layout**: one `AdwPreferencesPage` with one group per setting; the
  group description says what the setting does or what a change costs.
  No navigation: a setting that needs more than a few rows gets a
  pushed page on an `AdwNavigationView` then.
- **Changes** act at once (after the password) and are undone by
  switching back; no confirmation dialogs.
- **Unavailable** settings stay visible and insensitive with the reason
  in the subtitle.
- Light and dark follow the system; Preferences offer Follow System,
  Light and Dark (`phosh_toolkit.style`).
