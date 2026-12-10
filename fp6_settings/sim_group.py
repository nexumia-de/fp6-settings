"""The "SIM" group: which SIM the modem uses, and the mobile network."""

from gi.repository import Adw, Gtk
from phosh_toolkit import tasks

from fp6_settings import sim
from fp6_settings.host import DISMISSED

_SLOTS = [number for number, _, _ in sim.SLOTS]


class SimGroup(Adw.PreferencesGroup):
    def __init__(self, host, toast, changed):
        """`toast(text)` reports a failure; `changed()` runs after a
        change so the window reloads every group."""
        super().__init__(
            title="SIM",
            description="Switching restarts the modem: calls and mobile data "
            "are interrupted for a moment.",
        )
        self._host = host
        self._toast = toast
        self._changed = changed
        # True while show() sets the selection: not a change by the user.
        self._showing = False
        # True from a change by the user until its command ended: the
        # row stays as it is, also when the window reloads meanwhile.
        self._busy = False
        self.active = Adw.ComboRow(
            title="Active SIM",
            model=Gtk.StringList.new([label for _, label, _ in sim.SLOTS]),
            sensitive=False,
        )
        self.active.connect("notify::selected", self._on_selected)
        self.add(self.active)
        self.network = Adw.ActionRow(title="Mobile Network", use_markup=False)
        # The value is the content, the title its label.
        self.network.add_css_class("property")
        self.add(self.network)

    def show(self, state):
        if self._busy:
            return
        self._showing = True
        self.active.set_selected(_SLOTS.index(state.slot))
        self.active.set_sensitive(state.available)
        self.active.set_subtitle(
            "" if state.available else "fp6-sim is not installed on this phone"
        )
        self._showing = False
        self.network.set_subtitle(state.network or "No information")
        self.network.set_visible(state.available)

    def _on_selected(self, row, _pspec):
        if self._showing:
            return
        self._busy = True
        row.set_sensitive(False)
        tasks.run(sim.switch, self._on_done, self._host, _SLOTS[row.get_selected()])

    def _on_done(self, result, error):
        self._busy = False
        if error is not None or (not result.ok and result.code != DISMISSED):
            self._toast("Could not switch the SIM")
        # Also after a failure: the row goes back to the real state.
        self._changed()
