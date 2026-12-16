---
type: Decision Record
title: Push server through the management interface
description: FP6 Settings changes the UnifiedPush server only with KUnifiedPush's own D-Bus call setPushProvider, never by writing the distributor's config file.
tags: [decision, push, unifiedpush, dbus]
generated: { by: claude-code, at: 2026-12-16T17:10:00Z }
sources: ["[^src]", "[^kcm]"]
---

# Status

Proposed (2026-12-16) by the agent that wrote the Push group; the owner
asked for the setting and for reusing the distributor's own mechanism.

# Context

KUnifiedPush keeps the provider and its URL in
`~/.config/KDE/kunifiedpush-distributor.conf` over the package default
in `/etc/xdg/KDE/`. Every registered app has an endpoint on the current
server (for ntfy: a topic URL). A new server is useless to the apps
until each one has a new endpoint and, like Nuntius for its Matrix
pusher, has passed it on.

# Decision

Change the server only with `setPushProvider(provider, config)` on
`org.kde.kunifiedpush.Management` (`/Management`), the call of
KUnifiedPush's own settings module. In `Distributor::setPushProvider`
the distributor stores the values, unregisters every client from the old
server, disconnects, sets up the new provider, reconnects and registers
every client again; each gets `NewEndpoint`[^src]. The app sends only
ntfy's `Url` and `AuthMethod=None`.

Writing the file, with the distributor stopped or followed by a restart,
was rejected: the distributor would subscribe the stored topics on the
new server while the apps keep endpoints on the old one, and no app
would learn about it. So the server row is insensitive while the
distributor does not run.

# Consequences

- Needs the running distributor; the Push group offers a restart.
- During a change the apps briefly lose push; seen in a test with a
  fake app: one `NewEndpoint` with an empty address, then the new one.
- Only ntfy without login is offered; other providers and logins stay
  with the KCM or the file.

[^src]: https://invent.kde.org/libraries/kunifiedpush/-/blob/v26.08.3/src/distributor/distributor.cpp (`setPushProvider`, `setupPushProvider`)
[^kcm]: https://invent.kde.org/libraries/kunifiedpush/-/blob/v26.08.3/src/kcm/kcmpushnotifications.cpp (`setPushProviderConfiguration` → `m_mgmtIface->setPushProvider`)
