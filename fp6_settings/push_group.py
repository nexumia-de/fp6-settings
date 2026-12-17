"""The "Push" group: the push server with a dialog to change it, and below
it the apps that use push. A problem of the push service goes to the
window's banner, its restart to the page's Troubleshooting group."""

import logging

from gi.repository import Adw, Gtk
from phosh_toolkit.redact import redact

from fp6_settings import push
from fp6_settings.group import Problem, SettingGroup, button_row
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


# Statuses of a running push service that are problems.
_PROBLEMS = {
    push.NO_NETWORK: "Push notifications are not connected",
    push.AUTHENTICATION_ERROR: "The push server refused the login",
    push.NO_SETUP: "No push server is set up",
}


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
        # Opens a dialog, not a page: a pencil, not an arrow.
        self.server = Adw.ActionRow(title="Push Server", activatable=True, use_markup=False)
        self.server.add_suffix(Gtk.Image(icon_name="document-edit-symbolic"))
        self.server.connect("activated", lambda _: self.open_server_dialog())
        self.add(self.server)
        self.apps = Adw.ExpanderRow(title="Apps Using Push")
        self.app_rows = []
        self.apps_group = self.values()
        self.apps_group.add(self.apps)
        self.restart = button_row(
            "Restart Push Service",
            "Connects again when notifications stopped arriving",
            "view-refresh-symbolic",
            self.restart_service,
        )
        self.repairs.append(self.restart)
        self.dialog = None

    def update(self, state):
        self._state = state
        if state.running and state.error:
            # The raw error is for the log, not for the UI.
            log.warning("Push service error: %s", state.error)

        server = state.url.rstrip("/") or "None"
        if state.provider and state.provider != push.NTFY:
            server = f"{state.provider_name}: {server}"
        if not state.available:
            server = "Instant notifications are not available on this system"
        self.server.set_subtitle(server)
        # Changed only through the running distributor; other providers
        # need logins this app does not offer.
        self.server.set_sensitive(state.running and state.provider in ("", push.NTFY))
        self.problem = self._problem(state)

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
        self.apps_group.set_visible(state.available)

        self.restart.set_sensitive(state.unit.loaded)
        self.restart.set_visible(state.available)

    def _problem(self, state):
        """What is wrong with the push service, for the banner (P4, P5):
        a healthy, starting or unused service shows nothing."""
        if not state.available:
            return None
        if not state.running:
            # Available without an answer: the unit is there.
            return Problem("The push service is not running", "Restart", self.restart_service)
        text = _PROBLEMS.get(state.status)
        if text is None:
            return None
        if (
            state.status in (push.AUTHENTICATION_ERROR, push.NO_SETUP)
            and self.server.get_sensitive()
        ):
            return Problem(text, "Change Server", self.open_server_dialog)
        return Problem(text)

    def restart_service(self):
        self.start(
            push.restart,
            failure="Could not restart the push service",
            success="Push service restarted",
        )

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
