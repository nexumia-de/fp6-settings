"""The "Apps" group: the daily update of the nexumia apps; the row that
restarts the document portal goes to the page's Troubleshooting group."""

from fp6_settings import apps
from fp6_settings.group import SettingGroup, button_row, switch_row


class AppsGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(host, toast, changed, title="Apps")
        self.updates = switch_row(
            "Daily App Updates",
            "",
            lambda on: self.start(
                apps.set_updates, on, failure="Could not change the daily app updates"
            ),
        )
        self.add(self.updates)
        self.portal = button_row(
            "Repair App Start",
            "",
            "view-refresh-symbolic",
            lambda: self.start(
                apps.restart_portal,
                failure="Could not repair app start",
                success="App start repaired",
            ),
        )
        self.repairs.append(self.portal)

    def update(self, state):
        self.updates.set_active(state.updates.active)
        self.updates.set_sensitive(state.updates.loaded)
        self.updates.set_subtitle(
            "Updates the nexumia apps every morning, also over mobile data"
            if state.updates.loaded
            else "Daily app updates are not available on this system"
        )
        self.portal.set_sensitive(state.portal.loaded)
        self.portal.set_subtitle(
            "Helps when installed apps do not start"
            if state.portal.loaded
            else "Repairing app start is not available on this system"
        )
