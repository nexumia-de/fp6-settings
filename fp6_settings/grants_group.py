"""The "File Access" group: a switch for the daily clean-up and, in an
expander row below, the files and folders open to apps, each with a
button to pin it (the clean-up leaves it) and one to remove it."""

from gi.repository import Adw, Gtk

from fp6_settings import grants
from fp6_settings.group import SettingGroup, switch_row

# Toasts: at most about 35 characters (docs/design.md).
DAILY_FAILED = "Could not change daily clean-up"
PIN_FAILED = "Could not change file access"
REMOVE_FAILED = "Could not remove file access"


def where(grant):
    """The row's subtitle: the apps, the folder, and whether one of the
    apps runs."""
    parts = [", ".join(grant.apps) or "No app", grant.folder]
    if grant.running:
        parts.append("In use")
    return " · ".join(part for part in parts if part)


def remove_question(grant):
    """What removing `grant` costs, for the dialog that asks first."""
    apps = ", ".join(grant.apps)
    parts = [
        f"{apps} can open “{grant.name}” again only after it is picked there once more."
        if apps
        else f"“{grant.name}” is open to no app."
    ]
    if grant.running:
        parts.append("The app is running and may be using it.")
    if grant.kept:
        parts.append("It will no longer be pinned.")
    return " ".join(parts)


class GrantsGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(
            host,
            toast,
            changed,
            title="File Access",
            description="Files and folders picked in an app stay open to it; pin those "
            "an app opens again later, such as a download folder",
        )
        self.daily = switch_row(
            "Daily Clean-Up",
            "",
            lambda on: self.start(grants.set_daily, on, failure=DAILY_FAILED),
        )
        self.add(self.daily)
        # Closed at first: many files must not push the other settings
        # down the page.
        self.files = Adw.ExpanderRow(title="Files and Folders")
        self.values().add(self.files)
        # Rows of the grants.
        self.rows = []
        # Buttons by the id of their grant.
        self.keep_buttons = {}
        self.remove_buttons = {}

    def update(self, state):
        self.daily.set_active(state.timer.active)
        self.daily.set_sensitive(state.timer.loaded)
        self.daily.set_subtitle(
            "Removes access every day, except pinned files and those of running apps"
            if state.timer.loaded
            else "The daily clean-up is not available on this system"
        )
        for row in self.rows:
            self.files.remove(row)
        self.keep_buttons = {}
        self.remove_buttons = {}
        self.rows = [self._grant_row(grant) for grant in state.grants]
        for row in self.rows:
            self.files.add_row(row)
        if not state.available:
            self.files.set_subtitle("File access cannot be managed on this system")
        elif not state.grants:
            self.files.set_subtitle("None open to apps")
        else:
            self.files.set_subtitle(f"{len(state.grants)} open to apps")
        self.files.set_sensitive(bool(state.grants))
        if not state.grants:
            self.files.set_expanded(False)

    def _grant_row(self, grant):
        row = Adw.ActionRow(title=grant.name, subtitle=where(grant), use_markup=False)
        keep = Gtk.ToggleButton(
            icon_name="view-pin-symbolic",
            tooltip_text="Pin",
            valign=Gtk.Align.CENTER,
            active=grant.kept,
        )
        keep.add_css_class("flat")
        keep.update_property([Gtk.AccessibleProperty.LABEL], [f"Pin {grant.name}"])
        keep.connect(
            "toggled",
            lambda button: self.start(
                grants.set_kept, grant, button.get_active(), failure=PIN_FAILED
            ),
        )
        row.add_suffix(keep)
        self.keep_buttons[grant.id] = keep
        remove = Gtk.Button(
            icon_name="user-trash-symbolic",
            tooltip_text="Remove Access",
            valign=Gtk.Align.CENTER,
        )
        remove.add_css_class("flat")
        remove.update_property([Gtk.AccessibleProperty.LABEL], [f"Remove access to {grant.name}"])
        remove.connect("clicked", lambda _: self._ask_to_remove(grant))
        row.add_suffix(remove)
        self.remove_buttons[grant.id] = remove
        return row

    def _ask_to_remove(self, grant):
        """Ask first: there is no Undo, only the app's file chooser
        gives the access back."""
        if self.busy:
            return
        dialog = Adw.AlertDialog(heading="Remove Access?", body=remove_question(grant))
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("remove", "Remove")
        dialog.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")

        def answered(_, response):
            if response == "remove":
                self.start(grants.remove, grant, failure=REMOVE_FAILED)

        dialog.connect("response", answered)
        self.open_dialog(dialog)
