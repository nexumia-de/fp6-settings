"""The "Privacy" group: whether the connected Wi-Fi network is told the
phone's name, and below it what the network and devices nearby learn
about the phone."""

from gi.repository import Adw

from fp6_settings import privacy
from fp6_settings.group import SettingGroup, switch_row


def address_text(state):
    if state.network is None:
        return "Not connected to Wi-Fi"
    if state.per_network_address is None:
        return "Not known"
    if state.per_network_address:
        return "A different one for each network"
    return "The same one in every network"


def visible_text(state):
    if not state.quiet:
        return "In every network"
    if state.network is None:
        return "Only in trusted Wi-Fi networks"
    if state.trusted:
        return "Yes, this network is trusted"
    return "No, this network is not trusted"


def bluetooth_text(state):
    if state.bluetooth is None:
        return "Not available"
    if not state.bluetooth:
        return "Off"
    devices = "1 paired device" if state.paired == 1 else f"{state.paired} paired devices"
    return f"On, {devices}; uses the same address everywhere"


class PrivacyGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(
            host,
            toast,
            changed,
            title="Privacy",
            description="What the connected Wi-Fi network and devices nearby learn about the phone",
        )
        self._state = privacy.State()
        self.name = switch_row(
            "Send Device Name",
            "",
            lambda on: self.start(
                privacy.set_send_name,
                self._state.network,
                on,
                failure="Could not change the network",
            ),
        )
        self.add(self.name)
        # Read-only values, in their own list (design: one row kind per list).
        self._values = self.values()
        self.address = self._property("Wi-Fi Address")
        self.visible = self._property("Found by Other Devices")
        self.bluetooth = self._property("Bluetooth")

    def _property(self, title):
        row = Adw.ActionRow(title=title)
        row.add_css_class("property")
        self._values.add(row)
        return row

    def update(self, state):
        self._state = state
        connected = state.network is not None
        self.address.set_subtitle(address_text(state))
        self.name.set_active(connected and state.sends_name)
        self.name.set_sensitive(connected)
        self.name.set_subtitle(
            "Tells this network the phone's name, from the next connection on"
            if connected
            else "Not connected to Wi-Fi"
        )
        self.visible.set_subtitle(visible_text(state))
        self.bluetooth.set_subtitle(bluetooth_text(state))
