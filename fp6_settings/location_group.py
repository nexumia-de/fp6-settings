"""The "Location" group: a switch for the fake position and one for
each app that asked for the position."""

from gi.repository import Adw

from fp6_settings import location
from fp6_settings.group import SettingGroup, switch_row

_APP_FAILURE = "Could not change the permission"


class LocationGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(
            host,
            toast,
            changed,
            title="Location",
            description="Apps that asked for the position; a change applies the next "
            "time an app asks for it",
        )
        self._state = location.State()
        # Last accuracy other than none by app id: the table forgets it
        # when an app is switched off, and on must not grant more.
        self._granted = {}
        self.fake = switch_row(
            "Fake Location",
            "",
            lambda on: self.start(
                location.set_fake, self._state, on, failure="Could not change the fake location"
            ),
        )
        self.add(self.fake)
        # Rows of the apps, or the one row saying there are none.
        self.rows = []
        # Switch rows by the id of their app.
        self.app_rows = {}

    def update(self, state):
        self._state = state
        self.fake.set_active(state.fake_on)
        # Off always works; on needs a stored position.
        self.fake.set_sensitive(state.fake_available and (state.fake_on or bool(state.fake_args)))
        if not state.fake_available:
            subtitle = "A fake location is not available on this system"
        elif state.fake_on:
            subtitle = "Every app gets an invented position instead of the real one"
        elif state.fake_args:
            subtitle = "Gives every app the invented position that was last set"
        else:
            subtitle = "Set a position first, in a terminal: fp6-fake-location on LAT LON"
        self.fake.set_subtitle(subtitle)

        for row in self.rows:
            self.remove(row)
        self.rows = []
        self.app_rows = {}
        self._granted.update({app.id: app.accuracy for app in state.apps if app.allowed})
        for app in state.apps:
            row = Adw.SwitchRow(title=app.name, use_markup=False, active=app.allowed)
            row.connect("notify::active", self._on_app, app)
            self.app_rows[app.id] = row
            self.rows.append(row)
        if not state.available:
            self.rows.append(
                self._note("Not Available", "App permissions cannot be read on this system")
            )
        elif not state.apps:
            self.rows.append(self._note("No App Asked for the Position", ""))
        for row in self.rows:
            self.add(row)

    def _on_app(self, row, _, app):
        accuracy = self._granted.get(app.id, location.EXACT)
        self.start(location.set_allowed, app, row.get_active(), accuracy, failure=_APP_FAILURE)

    def _note(self, title, subtitle):
        return Adw.ActionRow(title=title, subtitle=subtitle, sensitive=False)
