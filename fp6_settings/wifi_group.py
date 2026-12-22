"""The "Trusted Wi-Fi" group: the trusted networks, each with a button
to stop trusting it, and a row that adds a network: one picked from the
saved networks if the tool takes a UUID after add, else the connected
one."""

from gi.repository import Adw, Gtk

from fp6_settings import wifi
from fp6_settings.group import SettingGroup, button_row
from fp6_settings.wifi_dialog import TrustDialog

_ACCEPTS = "SSH, KDE Connect, LocalSend and AusweisApp accept connections"
_ONLY = " only on trusted Wi-Fi networks"
# With wifi.FILTER installed.
_QUIET = ", and other devices find the phone,"


def _failure(_result, error):
    """The toast for a change that failed."""
    if isinstance(error, wifi.NotConnected):
        return f"Connect to “{error}” and try again"
    return "Could not change trusted networks"


class WifiGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(
            host,
            toast,
            changed,
            title="Trusted Wi-Fi",
            description=_ACCEPTS + _ONLY,
        )
        self._state = wifi.State()
        # Rows of the trusted networks, or the one row saying there are none.
        self.rows = []
        # Buttons by the UUID of their network.
        self.remove_buttons = {}
        # The open TrustDialog, for tests.
        self.dialog = None
        self.add_row = button_row(
            "Trust Connected Network", "", "list-add-symbolic", self._add_activated
        )
        self.add_row.set_use_markup(False)
        self.add(self.add_row)

    def update(self, state):
        self._state = state
        self.set_description(_ACCEPTS + (_QUIET if state.quiet else "") + _ONLY)
        for row in self.rows:
            self.remove(row)
        self.remove(self.add_row)
        self.rows = []
        self.remove_buttons = {}
        for network in state.trusted:
            self.rows.append(self._network_row(state, network))
        if not state.available:
            self.rows.append(
                self._note("Not Available", "Trusted networks cannot be managed on this system")
            )
        elif not state.trusted:
            self.rows.append(self._note("No Trusted Networks", ""))
        for row in self.rows:
            self.add(row)
        # Last, under the list it adds to.
        self.add(self.add_row)
        if state.adds_uuid:
            # Any saved network; hidden when every one is trusted.
            self.add_row.set_title("Trust Network…")
            self.add_row.set_visible(bool(state.untrusted))
            self.add_row.set_sensitive(True)
            self.add_row.set_subtitle("")
            return
        self.add_row.set_title("Trust Connected Network")
        can_add = state.current is not None and not state.current_trusted
        self.add_row.set_visible(state.available and not state.current_trusted)
        self.add_row.set_sensitive(can_add)
        self.add_row.set_subtitle(state.current.name if state.current else "Not connected to Wi-Fi")

    def _add_activated(self):
        state = self._state
        if not state.adds_uuid:
            self.start(wifi.add, state, state.current, failure=_failure)
            return
        self.dialog = TrustDialog(
            state.untrusted,
            state.current,
            lambda network: self.start(wifi.add, state, network, failure=_failure),
        )
        self.dialog.present(self.get_root())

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
            button.connect("clicked", lambda _: self._remove(network))
            row.add_suffix(button)
            self.remove_buttons[network.uuid] = button
        return row

    def _remove(self, network):
        """Stop trusting `network`; the toast offers Undo while the tool
        can trust it again, else says when it can, without the name: a
        toast is one line, about 35 characters at 360 px."""
        state = self._state
        if state.addable(network):
            self.start(
                wifi.remove,
                state,
                network,
                failure=_failure,
                success=f"Removed “{network.name}”",
                undo=lambda: self.start(wifi.add, state, network, failure=_failure),
            )
        else:
            self.start(
                wifi.remove,
                state,
                network,
                failure=_failure,
                success="Removed; connect to trust it again",
            )

    def _note(self, title, subtitle):
        return Adw.ActionRow(title=title, subtitle=subtitle, sensitive=False)
