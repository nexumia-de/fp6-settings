import pytest
from phosh_toolkit.testing import run_until

from fp6_settings import sim, wifi
from fp6_settings.demo import DemoHost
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
        self.changes = 0
        self.group = group_class(host, self.toasts.append, self.changed)
        self.group.show(module.load(host))

    def changed(self):
        self.changes += 1
        self.group.show(self.module.load(self.host))

    def wait(self, changes=1):
        run_until(lambda: self.changes >= changes)


def titles(group):
    return [row.get_title() for row in group._others]


def test_wifi_shows_the_connected_and_the_other_trusted_networks():
    h = Harness(WifiGroup, wifi, DemoHost())
    assert h.group.switch.get_title() == "Home"
    assert h.group.switch.get_sensitive() and not h.group.switch.get_active()
    assert titles(h.group) == ["Office"]
    assert h.host.root_calls == []


def test_wifi_switch_trusts_the_connected_network():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.group.switch.set_active(True)
    assert not h.group.switch.get_sensitive()
    h.wait()
    assert h.host.root_calls == [[wifi.TOOL, "add"]]
    assert h.group.switch.get_active() and h.group.switch.get_sensitive()
    assert h.toasts == []
    h.group.switch.set_active(False)
    h.wait(2)
    assert h.host.root_calls[-1] == [wifi.TOOL, "remove"]
    assert not h.group.switch.get_active()


def test_wifi_dismissed_password_goes_back_without_a_message():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.host.root_code = DISMISSED
    h.group.switch.set_active(True)
    h.wait()
    assert not h.group.switch.get_active()
    assert h.toasts == []
    # Going back was not taken for another change by the user.
    assert len(h.host.root_calls) == 1


def test_wifi_failure_goes_back_with_a_message():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.host.root_code = 1
    h.group.switch.set_active(True)
    h.wait()
    assert not h.group.switch.get_active()
    assert h.toasts == ["Could not change the trusted networks"]


def test_wifi_keeps_the_row_while_a_change_runs():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.group.switch.set_active(True)
    # The window reloads (it became active again) before the command ended.
    h.group.show(wifi.State(available=True))
    assert h.group.switch.get_active() and not h.group.switch.get_sensitive()
    h.wait()


def test_wifi_without_connection_or_tool_cannot_be_switched():
    host = DemoHost()
    host.active = None
    h = Harness(WifiGroup, wifi, host)
    assert h.group.switch.get_title() == "Not Connected to Wi-Fi"
    assert not h.group.switch.get_sensitive()
    assert titles(h.group) == ["Office"]
    host.tools = set()
    h.changed()
    assert h.group.switch.get_title() == "Not Available"
    assert not h.group.switch.get_sensitive()
    assert titles(h.group) == []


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
    assert not h.group.network.get_visible()


def test_window_loads_and_reloads_after_a_change():
    host = DemoHost()
    window = Window(None, host)
    run_until(lambda: window.loaded >= 1)
    assert window.wifi.switch.get_title() == "Home"
    assert window.sim.active.get_selected() == 0
    window.wifi.switch.set_active(True)
    run_until(lambda: window.loaded >= 2)
    assert window.wifi.switch.get_active() and window.wifi.switch.get_sensitive()
    window.destroy()
