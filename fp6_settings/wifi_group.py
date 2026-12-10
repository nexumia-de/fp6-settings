"""The "Trusted Wi-Fi" group: a switch for the connected network and the
other trusted networks below it."""

from gi.repository import Adw
from phosh_toolkit import tasks

from fp6_settings import wifi
from fp6_settings.host import DISMISSED


class WifiGroup(Adw.PreferencesGroup):
    def __init__(self, host, toast, changed):
        """`toast(text)` reports a failure; `changed()` runs after a
        change so the window reloads every group."""
        super().__init__(
            title="Trusted Wi-Fi",
            description="SSH, KDE Connect, LocalSend and AusweisApp accept "
            "connections only on trusted Wi-Fi networks.",
        )
        self._host = host
        self._toast = toast
        self._changed = changed
        # True while show() sets the switch: not a change by the user.
        self._showing = False
        # True from a change by the user until its command ended: the
        # row stays as it is, also when the window reloads meanwhile.
        self._busy = False
        self._others = []
        self.switch = Adw.SwitchRow(title="Not Connected to Wi-Fi", sensitive=False)
        self.switch.connect("notify::active", self._on_switch)
        self.add(self.switch)

    def show(self, state):
        if self._busy:
            return
        self._showing = True
        if not state.available:
            self.switch.set_title("Not Available")
            self.switch.set_subtitle("fp6-trusted-wlan is not installed on this phone")
        elif state.current is None:
            self.switch.set_title("Not Connected to Wi-Fi")
            self.switch.set_subtitle("Connect to a network to trust it")
        else:
            self.switch.set_title(state.current.name)
            self.switch.set_subtitle("Trust the connected network")
        self.switch.set_active(state.current_trusted)
        self.switch.set_sensitive(state.available and state.current is not None)
        self._showing = False
        for row in self._others:
            self.remove(row)
        self._others = [
            Adw.ActionRow(title=network.name, subtitle="Trusted", use_markup=False)
            for network in state.others
        ]
        for row in self._others:
            self.add(row)

    def _on_switch(self, row, _pspec):
        if self._showing:
            return
        self._busy = True
        row.set_sensitive(False)
        tasks.run(wifi.set_trusted, self._on_done, self._host, row.get_active())

    def _on_done(self, result, error):
        self._busy = False
        if error is not None or (not result.ok and result.code != DISMISSED):
            self._toast("Could not change the trusted networks")
        # Also after a failure: the switch goes back to the real state.
        self._changed()
