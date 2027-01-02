"""The "File Access" group: a switch for the daily clean-up and, in a
list below, the files and folders open to apps, each with a button to
keep it and one to remove it."""

from gi.repository import Adw, Gtk

from fp6_settings import grants
from fp6_settings.group import SettingGroup, switch_row


class GrantsGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(
            host,
            toast,
            changed,
            title="File Access",
            description="Files and folders picked in an app stay open to it until "
            "they are removed; the daily clean-up leaves the kept ones",
        )
        self.daily = switch_row(
            "Daily Clean-Up",
            "",
            lambda on: self.start(grants.set_daily, on, failure="Could not change daily clean-up"),
        )
        self.add(self.daily)
        self.list = self.values()
        # Rows of the grants, or the one row saying there are none.
        self.rows = []
        # Buttons by the id of their grant.
        self.keep_buttons = {}
        self.remove_buttons = {}

    def update(self, state):
        self.daily.set_active(state.timer.active)
        self.daily.set_sensitive(state.timer.loaded)
        self.daily.set_subtitle(
            "Removes access every day, except kept files and those of running apps"
            if state.timer.loaded
            else "The daily clean-up is not available on this system"
        )
        for row in self.rows:
            self.list.remove(row)
        self.keep_buttons = {}
        self.remove_buttons = {}
        self.rows = [self._grant_row(grant) for grant in state.grants]
        if not state.available:
            self.rows.append(
                self._note("Not Available", "File access cannot be managed on this system")
            )
        elif not state.grants:
            self.rows.append(self._note("No App Has Access to Files", ""))
        for row in self.rows:
            self.list.add(row)

    def _grant_row(self, grant):
        row = Adw.ActionRow(
            title=grant.name, subtitle=", ".join(grant.apps) or "No app", use_markup=False
        )
        keep = Gtk.ToggleButton(
            icon_name="view-pin-symbolic",
            tooltip_text="Keep",
            valign=Gtk.Align.CENTER,
            active=grant.kept,
        )
        keep.add_css_class("flat")
        keep.update_property([Gtk.AccessibleProperty.LABEL], [f"Keep {grant.name}"])
        keep.connect(
            "toggled",
            lambda button: self.start(
                grants.set_kept, grant, button.get_active(), failure="Could not change file access"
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
        # No Undo: only the app's file chooser can give the access back.
        remove.connect(
            "clicked",
            lambda _: self.start(
                grants.remove,
                grant,
                failure="Could not remove file access",
                success="Removed; the app can ask again",
            ),
        )
        row.add_suffix(remove)
        self.remove_buttons[grant.id] = remove
        return row

    def _note(self, title, subtitle):
        return Adw.ActionRow(title=title, subtitle=subtitle, sensitive=False)
