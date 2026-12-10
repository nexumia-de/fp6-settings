"""The "Trusted Wi-Fi" group: the trusted networks, each with a button
to stop trusting it, and a row that adds the connected network."""

from gi.repository import Adw, Gtk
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
        # True from a change by the user until its command ended: the
        # group stays as it is, also when the window reloads meanwhile.
        self._busy = False
        self._state = wifi.State()
        # Rows of the trusted networks, or the one row saying there are none.
        self.rows = []
        # Buttons by the UUID of their network.
        self.remove_buttons = {}
        self.add_row = Adw.ActionRow(title="Trust Connected Network", use_markup=False)
        self.add_row.add_prefix(Gtk.Image(icon_name="list-add-symbolic"))
        self.add_row.connect("activated", self._on_add)
        self.add(self.add_row)

    def show(self, state):
        if self._busy:
            return
        self._state = state
        for row in self.rows:
            self.remove(row)
        self.remove(self.add_row)
        self.rows = []
        self.remove_buttons = {}
        for network in state.trusted:
            self.rows.append(self._network_row(state, network))
        if not state.available:
            self.rows.append(self._note("Not Available", "fp6-trusted-wlan is not installed"))
        elif not state.trusted:
            self.rows.append(self._note("No Trusted Networks", ""))
        for row in self.rows:
            self.add(row)
        # Last, under the list it adds to.
        self.add(self.add_row)
        can_add = state.current is not None and not state.current_trusted
        self.add_row.set_visible(state.available and not state.current_trusted)
        self.add_row.set_sensitive(can_add)
        self.add_row.set_activatable(can_add)
        self.add_row.set_subtitle(state.current.name if state.current else "Not connected to Wi-Fi")

    def _network_row(self, state, network):
        row = Adw.ActionRow(
            title=network.name,
            subtitle="Connected" if network == state.current else "",
            use_markup=False,
        )
        if state.removable(network):
            button = Gtk.Button(
                icon_name="user-trash-symbolic",
                tooltip_text="Stop Trusting",
                valign=Gtk.Align.CENTER,
            )
            button.add_css_class("flat")
            button.update_property(
                [Gtk.AccessibleProperty.LABEL], [f"Stop trusting {network.name}"]
            )
            button.connect("clicked", self._on_remove, network)
            row.add_suffix(button)
            self.remove_buttons[network.uuid] = button
        return row

    def _note(self, title, subtitle):
        return Adw.ActionRow(title=title, subtitle=subtitle, sensitive=False)

    def _start(self, change, *args):
        self._busy = True
        self.set_sensitive(False)
        tasks.run(change, self._on_done, self._host, *args)

    def _on_add(self, _row):
        self._start(wifi.add_current)

    def _on_remove(self, _button, network):
        self._start(wifi.remove, self._state, network)

    def _on_done(self, result, error):
        self._busy = False
        self.set_sensitive(True)
        if error is not None or (not result.ok and result.code != DISMISSED):
            self._toast("Could not change the trusted networks")
        # Also after a failure: the list shows the real state again.
        self._changed()
