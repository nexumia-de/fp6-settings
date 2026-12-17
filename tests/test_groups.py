import pytest
from gi.repository import Adw
from phosh_toolkit.testing import run_until

from fp6_settings import backup, sim, wifi
from fp6_settings.demo import HOME, OFFICE, DemoHost
from fp6_settings.host import DISMISSED
from fp6_settings.sim_group import SimGroup
from fp6_settings.wifi_group import WifiGroup
from fp6_settings.window import Window

pytestmark = pytest.mark.usefixtures("display")


class Harness:
    """A group with the window's part: toasts are recorded and a change
    reloads the group."""

    def __init__(self, group_class, module, host):
        self.host = host
        self.module = module
        self.toasts = []
        # Undo of the last toast that offered one.
        self.undo = None
        self.changes = 0
        self.group = group_class(host, self.toast, self.changed)
        self.group.show(module.load(host))

    def toast(self, text, undo=None):
        self.toasts.append(text)
        self.undo = undo

    def changed(self):
        self.changes += 1
        self.group.show(self.module.load(self.host))

    def wait(self, changes=1):
        run_until(lambda: self.changes >= changes)


def titles(group):
    return [row.get_title() for row in group.rows]


def test_wifi_lists_trusted_networks_and_offers_the_connected_one():
    h = Harness(WifiGroup, wifi, DemoHost())
    assert titles(h.group) == ["Office"]
    assert h.group.add_row.get_visible() and h.group.add_row.get_sensitive()
    assert h.group.add_row.get_subtitle() == "Home"
    assert h.host.root_calls == []


def test_wifi_add_trusts_the_connected_network():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.group.add_row.activate()
    assert not h.group.get_sensitive()
    h.wait()
    assert h.host.root_calls == [[wifi.TOOL, "add"]]
    assert titles(h.group) == ["Office", "Home"]
    assert h.group.rows[1].get_subtitle() == "Connected"
    # Nothing left to add.
    assert not h.group.add_row.get_visible()
    assert h.group.get_sensitive() and h.toasts == []


def test_wifi_remove_button_stops_trusting_that_network():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.group.remove_buttons[OFFICE].emit("clicked")
    h.wait()
    assert h.host.root_calls == [[wifi.TOOL, "remove", OFFICE]]
    assert titles(h.group) == ["No Trusted Networks"]
    assert h.group.remove_buttons == {}
    assert h.toasts == ["“Office” removed"]


def test_wifi_undo_trusts_a_removed_network_that_is_not_connected():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.group.remove_buttons[OFFICE].emit("clicked")
    h.wait()
    h.undo()
    h.wait(2)
    assert h.host.root_calls[-1] == [wifi.TOOL, "add", OFFICE]
    assert titles(h.group) == ["Office"]


def test_wifi_undo_with_the_first_tool_version_trusts_the_connected_network():
    host = DemoHost()
    host.takes_uuid = False
    host.trusted = [HOME]
    h = Harness(WifiGroup, wifi, host)
    h.group.remove_buttons[HOME].emit("clicked")
    h.wait()
    h.undo()
    h.wait(2)
    assert h.host.root_calls == [[wifi.TOOL, "remove"], [wifi.TOOL, "add"]]
    assert titles(h.group) == ["Home"]


def test_wifi_without_add_by_uuid_says_when_a_network_can_be_trusted_again():
    host = DemoHost()
    host.adds_uuid = False
    h = Harness(WifiGroup, wifi, host)
    h.group.remove_buttons[OFFICE].emit("clicked")
    h.wait()
    assert h.host.root_calls == [[wifi.TOOL, "remove", OFFICE]]
    assert h.toasts == ["“Office” removed; connect to it to trust it again"]
    assert h.undo is None


def test_wifi_first_tool_version_offers_remove_for_the_connected_network_only():
    host = DemoHost()
    host.takes_uuid = False
    host.trusted = [OFFICE, HOME]
    h = Harness(WifiGroup, wifi, host)
    assert list(h.group.remove_buttons) == [HOME]
    h.group.remove_buttons[HOME].emit("clicked")
    h.wait()
    assert h.host.root_calls == [[wifi.TOOL, "remove"]]
    assert titles(h.group) == ["Office"]


def test_wifi_dismissed_password_changes_nothing_without_a_message():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.host.root_code = DISMISSED
    h.group.add_row.activate()
    h.wait()
    assert titles(h.group) == ["Office"] and h.toasts == []
    assert h.group.get_sensitive() and len(h.host.root_calls) == 1


def test_wifi_failure_shows_a_message():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.host.root_code = 1
    h.group.add_row.activate()
    h.wait()
    assert titles(h.group) == ["Office"]
    assert h.toasts == ["Could not change the trusted networks"]


def test_wifi_keeps_the_list_while_a_change_runs():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.group.add_row.activate()
    # The window reloads (it became active again) before the command ended.
    h.group.show(wifi.State(available=True))
    assert titles(h.group) == ["Office"] and not h.group.get_sensitive()
    h.wait()


def test_wifi_without_connection_or_tool_cannot_add():
    host = DemoHost()
    host.active = None
    h = Harness(WifiGroup, wifi, host)
    assert titles(h.group) == ["Office"]
    assert h.group.add_row.get_visible() and not h.group.add_row.get_sensitive()
    assert h.group.add_row.get_subtitle() == "Not connected to Wi-Fi"
    host.tools = set()
    h.changed()
    assert titles(h.group) == ["Not Available"]
    assert not h.group.add_row.get_visible()
    assert h.group.rows[0].get_subtitle() == "Trusted networks cannot be managed on this system"


def test_sim_shows_and_switches_the_slot():
    h = Harness(SimGroup, sim, DemoHost())
    assert h.group.active.get_selected() == 0
    assert h.group.network.get_subtitle() == "Example Mobile · 5G · connected"
    h.group.active.set_selected(1)
    h.wait()
    assert h.host.root_calls == [[sim.TOOL, "physical"]]
    assert h.group.active.get_selected() == 1 and h.group.active.get_sensitive()
    assert h.toasts == []


def test_sim_failure_goes_back_with_a_message():
    h = Harness(SimGroup, sim, DemoHost())
    h.host.root_code = 1
    h.group.active.set_selected(1)
    h.wait()
    assert h.group.active.get_selected() == 0
    assert h.toasts == ["Could not switch the SIM"]
    assert len(h.host.root_calls) == 1


def test_sim_without_tool():
    host = DemoHost()
    host.tools = set()
    h = Harness(SimGroup, sim, host)
    assert not h.group.active.get_sensitive()
    assert not h.group.network_group.get_visible()
    assert h.group.active.get_subtitle() == "Switching the SIM is not available on this system"


def rows(group):
    """The rows of a preferences group, in order."""
    listbox = group.get_first_child().get_last_child().get_first_child()
    return [r for r in listbox if isinstance(r, Adw.PreferencesRow)]


def test_window_loads_and_reloads_after_a_change():
    host = DemoHost()
    window = Window(None, host)
    run_until(lambda: window.loaded >= 1)
    assert titles(window.wifi) == ["Office"]
    assert window.sim.active.get_selected() == 0
    assert window.calls.earpiece.get_active()
    assert not window.backup.status.get_visible()
    assert not window.android.running.get_active()
    assert window.apps.updates.get_active()
    assert not window.banner.get_revealed()
    assert [r.get_title() for r in rows(window.troubleshooting)] == [
        "Repair VoLTE",
        "Restart Push Service",
        "Repair App Start",
    ]
    assert host.unit_calls == [] and host.root_calls == []
    window.wifi.add_row.activate()
    run_until(lambda: window.loaded >= 2)
    assert titles(window.wifi) == ["Office", "Home"] and window.wifi.get_sensitive()
    window.destroy()


def test_window_banner_shows_the_first_problem_and_its_button():
    host = DemoHost()
    host.units[(backup.SERVICE, False)][0] = "failed"
    window = Window(None, host)
    run_until(lambda: window.loaded >= 1)
    assert window.banner.get_revealed()
    assert window.banner.get_title() == "The last backup failed"
    assert window.banner.get_button_label() == "Back Up Now"
    window.banner.emit("button-clicked")
    run_until(lambda: window.loaded >= 2)
    assert not window.banner.get_revealed()
    assert host.unit_calls[-1][-1] == backup.SERVICE
    window.destroy()
