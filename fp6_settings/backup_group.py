"""The "Backup" group: when the last backup succeeded, how the last run
went, and a row that starts one now."""

from datetime import datetime

from gi.repository import Adw

from fp6_settings import backup
from fp6_settings.group import SettingGroup, button_row


def when(seconds):
    """A time stamp as local date and time, or "Never"."""
    if seconds is None:
        return "Never"
    return datetime.fromtimestamp(seconds).strftime("%Y-%m-%d %H:%M")


class BackupGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(host, toast, changed, title="Backup")
        self.last = Adw.ActionRow(title="Last Successful Backup")
        self.last.add_css_class("property")
        self.add(self.last)
        self.status = Adw.ActionRow(title="Status")
        self.status.add_css_class("property")
        self.add(self.status)
        self.now = button_row(
            "Back Up Now",
            "",
            "document-save-symbolic",
            lambda: self.start(
                backup.start, failure="Could not start the backup", success="Backup started"
            ),
        )
        self.add(self.now)

    def update(self, state):
        available = state.service.loaded
        self.last.set_subtitle(when(state.last_success))
        self.last.set_visible(available)
        self.status.set_subtitle(state.status)
        self.status.set_visible(available)
        self.now.set_sensitive(available and not state.service.activating)
        self.now.set_subtitle(
            "Needs the home network or the tunnel to the backup server"
            if available
            else "Backups are not available on this system"
        )
