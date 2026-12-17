"""The "SIM" group: which SIM the modem uses, and the mobile network."""

from gi.repository import Adw, Gtk

from fp6_settings import sim
from fp6_settings.group import SettingGroup

_SLOTS = [number for number, _, _ in sim.SLOTS]


class SimGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(
            host,
            toast,
            changed,
            title="SIM",
            description="Switching restarts the modem: calls and mobile data "
            "are interrupted for a moment",
        )
        self.active = Adw.ComboRow(
            title="Active SIM",
            model=Gtk.StringList.new([label for _, label, _ in sim.SLOTS]),
            sensitive=False,
        )
        self.active.connect(
            "notify::selected",
            lambda row, _: self.start(
                sim.switch, _SLOTS[row.get_selected()], failure="Could not switch the SIM"
            ),
        )
        self.add(self.active)
        self.network = Adw.ActionRow(title="Mobile Network", use_markup=False)
        # The value is the content, the title its label.
        self.network.add_css_class("property")
        self.network_group = self.values()
        self.network_group.add(self.network)

    def update(self, state):
        self.active.set_selected(_SLOTS.index(state.slot))
        self.active.set_sensitive(state.available)
        self.active.set_subtitle(
            "" if state.available else "Switching the SIM is not available on this system"
        )
        self.network.set_subtitle(state.network or "No information")
        self.network_group.set_visible(state.available)
