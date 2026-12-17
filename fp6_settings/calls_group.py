"""The "Calls" group: the earpiece router and the microphone gain; the
VoLTE repair goes to the page's Troubleshooting group."""

from gi.repository import Adw, Gtk

from fp6_settings import calls
from fp6_settings.group import SettingGroup, button_row, switch_row


class CallsGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(
            host,
            toast,
            changed,
            title="Calls",
            description="Lower the microphone gain if a headset sounds overdriven; "
            "changing it interrupts calls for a moment",
        )
        self.repair = button_row(
            "Repair VoLTE",
            "",
            "view-refresh-symbolic",
            lambda: self.start(
                calls.repair_volte,
                failure="Could not repair calls",
                success="Calls repaired",
            ),
        )
        self.repairs.append(self.repair)
        self.earpiece = switch_row(
            "Earpiece for Calls",
            "",
            lambda on: self.start(
                calls.set_earpiece, on, failure="Could not change where call audio goes"
            ),
        )
        self.add(self.earpiece)
        self.gain = Adw.ComboRow(
            title="Microphone Gain",
            model=Gtk.StringList.new([f"{gain}×" for gain in calls.GAINS]),
        )
        self.gain.connect(
            "notify::selected",
            lambda row, _: self.start(
                calls.set_gain,
                calls.GAINS[row.get_selected()],
                failure="Could not change the microphone gain",
            ),
        )
        self.add(self.gain)

    def update(self, state):
        self.repair.set_sensitive(state.imsd.loaded)
        self.repair.set_subtitle(
            "Helps when calls over 4G stopped working; calls fail for a few seconds"
            if state.imsd.loaded
            else "Repairing calls is not available on this system"
        )
        self.earpiece.set_active(state.earpiece.active)
        self.earpiece.set_sensitive(state.earpiece.loaded)
        self.earpiece.set_subtitle(
            "Call audio goes to the earpiece instead of the speaker"
            if state.earpiece.loaded
            else "Routing call audio to the earpiece is not available on this system"
        )
        self.gain.set_selected(calls.GAINS.index(state.gain))
        self.gain.set_sensitive(state.gain_available)
        self.gain.set_subtitle(
            "What the other side hears"
            if state.gain_available
            else "Changing the microphone gain is not available on this system"
        )
