"""The "Push" group: the push service and its state, the push server with
a dialog to change it, and the apps that use push."""

import logging

from gi.repository import Adw, Gtk
from phosh_toolkit.redact import redact

from fp6_settings import push
from fp6_settings.group import SettingGroup, button_row
from fp6_settings.push_server_dialog import ServerDialog

log = logging.getLogger(__name__)


def _failure(result, error):
    """push's own sentences as they are; anything else (stderr of busctl,
    an exception) goes to the log, the toast says what failed."""
    text = result.err.strip() if result else ""
    if text in push.MESSAGES:
        return text
    log.warning("Push server not changed: %s", redact(text or str(error), None))
    return "Could not change the push server"


class PushGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(
            host,
            toast,
            changed,
            title="Push",
            description="Apps get notifications through one push service; "
            "the server is chosen here for all of them",
        )
        self._state = push.State()
        self.service = Adw.ActionRow(title="Push Service", use_markup=False)
        self.service.add_css_class("property")
        self.add(self.service)
        # Opens a dialog, not a page: a pencil, not an arrow.
        self.server = Adw.ActionRow(title="Push Server", activatable=True, use_markup=False)
        self.server.add_suffix(Gtk.Image(icon_name="document-edit-symbolic"))
        self.server.connect("activated", lambda _: self.open_server_dialog())
        self.add(self.server)
        self.apps = Adw.ExpanderRow(title="Apps Using Push")
        self.app_rows = []
        self.add(self.apps)
        self.restart = button_row(
            "Restart Push Service",
            "Connects again when notifications stopped arriving",
            "view-refresh-symbolic",
            lambda: self.start(
                push.restart,
                failure="Could not restart the push service",
                success="Push service restarted",
            ),
        )
        self.add(self.restart)
        self.dialog = None

    def update(self, state):
        self._state = state
        if not state.available:
            status = "Instant notifications are not available on this system"
        elif not state.running:
            status = "Not running"
        else:
            status = push.STATUS[state.status]
            if state.error:
                # The raw error is for the log, not for a row value.
                log.warning("Push service error: %s", state.error)
        self.service.set_subtitle(status)

        server = state.url.rstrip("/") or "None"
        if state.provider and state.provider != push.NTFY:
            server = f"{state.provider_name}: {server}"
        self.server.set_subtitle(server)
        self.server.set_visible(state.available)
        # Changed only through the running distributor; other providers
        # need logins this app does not offer.
        self.server.set_sensitive(state.running and state.provider in ("", push.NTFY))

        for row in self.app_rows:
            self.apps.remove(row)
        self.app_rows = [
            Adw.ActionRow(title=app.name, subtitle=app.description, use_markup=False)
            for app in state.apps
        ]
        for row in self.app_rows:
            self.apps.add_row(row)
        count = len(state.apps)
        self.apps.set_subtitle(f"{count} app{'' if count == 1 else 's'}" if count else "None")
        self.apps.set_sensitive(count > 0)
        self.apps.set_visible(state.available)

        self.restart.set_sensitive(state.unit.loaded)
        self.restart.set_visible(state.available)

    def open_server_dialog(self):
        if not self.server.get_sensitive():
            return None
        self.dialog = ServerDialog(self._state.url.rstrip("/"), self.change_server)
        self.dialog.present(self.get_root())
        return self.dialog

    def change_server(self, text):
        self.start(
            push.set_server,
            self._state,
            text,
            failure=_failure,
            success="Push server changed",
        )
