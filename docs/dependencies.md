---
type: Reference
title: Dependencies
description: What FP6 Settings needs at run time and the pinned phosh-toolkit tag.
tags: [dependencies, licensing]
generated: { by: claude-code/2.1.332, at: 2026-12-10T20:01:00Z }
---

Nothing is bundled except the toolkit's Python package.

| Dependency | Version | Licence | From |
|---|---|---|---|
| `phosh-toolkit` (`lib/phosh_toolkit`) | v0.14.0 (`a74da6925d529501d48faa96d03c0a419f0b905f`) | GPL-3.0-or-later (read from its `LICENSE`; compatible with AGPL-3.0-or-later) | submodule `toolkit/`, installed into the app's own directory with its licence text |

From the system: Python ≥ 3.12, PyGObject, GTK 4, libadwaita ≥ 1.5,
libsoup 3 and libsecret (used by the toolkit's Report a Problem),
polkit's `pkexec`, NetworkManager's `nmcli`, ModemManager's `mmcli`, systemd's `busctl`;
optional: KUnifiedPush (`kunifiedpush`) for the Push group.

Moving to a new toolkit tag: `git -C toolkit fetch --tags`,
`git -C toolkit checkout v<version>`, `git add toolkit` (else
`scripts/check.sh` goes back to the committed tag), update the table, run
`scripts/check.sh`.
Development tools (`requirements-dev.txt`) and GitHub Actions are pinned
and updated by Dependabot.
