import pytest
from gi.repository import Adw
from phosh_toolkit.testing import run_until

from fp6_settings import backup, sim, wifi
from fp6_settings.demo import CAFE, HOME, LIBRARY, OFFICE, DemoHost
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


def connected_only_host():
    """A tool that takes no UUID after add: the add row trusts the
    connected network."""
    host = DemoHost()
    host.adds_uuid = False
    return host


def trust(h, uuid=HOME):
    """Tap the add row and, if it opens the dialog, the row of `uuid`."""
    h.group.add_row.activate()
    if h.group.dialog is not None:
        h.group.dialog.rows[uuid].activate()


def test_wifi_lists_trusted_networks_and_offers_the_connected_one():
    h = Harness(WifiGroup, wifi, connected_only_host())
    assert titles(h.group) == ["Office"]
    assert h.group.add_row.get_visible() and h.group.add_row.get_sensitive()
    assert h.group.add_row.get_subtitle() == "Home"
    assert h.host.root_calls == []


def test_wifi_add_trusts_the_connected_network():
    h = Harness(WifiGroup, wifi, connected_only_host())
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


@pytest.mark.parametrize("active", [HOME, CAFE])
def test_wifi_undo_of_the_connected_network_names_it_when_the_tool_can(active):
    host = DemoHost()
    host.trusted = [HOME]
    h = Harness(WifiGroup, wifi, host)
    h.group.remove_buttons[HOME].emit("clicked")
    h.wait()
    # Still connected, or on another network by the time Undo is tapped.
    host.active = active
    h.undo()
    h.wait(2)
    assert h.host.root_calls == [[wifi.TOOL, "remove"], [wifi.TOOL, "add", HOME]]
    assert host.trusted == [HOME]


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


def test_wifi_undo_without_add_by_uuid_never_trusts_another_network(caplog):
    host = connected_only_host()
    host.trusted = [HOME]
    h = Harness(WifiGroup, wifi, host)
    h.group.remove_buttons[HOME].emit("clicked")
    h.wait()
    # The phone joins another network while the toast is shown.
    host.active = CAFE
    h.undo()
    h.wait(2)
    assert h.host.root_calls == [[wifi.TOOL, "remove"]]
    assert titles(h.group) == ["No Trusted Networks"]
    assert h.toasts[-1] == "Connect to “Home” and try again"
    # Expected, not a bug: no traceback with the network's name.
    assert caplog.records == []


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
    trust(h)
    h.wait()
    assert titles(h.group) == ["Office"] and h.toasts == []
    assert h.group.get_sensitive() and len(h.host.root_calls) == 1


def test_wifi_failure_shows_a_message():
    h = Harness(WifiGroup, wifi, DemoHost())
    h.host.root_code = 1
    trust(h)
    h.wait()
    assert titles(h.group) == ["Office"]
    assert h.toasts == ["Could not change the trusted networks"]


def test_wifi_keeps_the_list_while_a_change_runs():
    h = Harness(WifiGroup, wifi, DemoHost())
    trust(h)
    # The window reloads (it became active again) before the command ended.
    h.group.show(wifi.State(available=True))
    assert titles(h.group) == ["Office"] and not h.group.get_sensitive()
    h.wait()


def test_wifi_without_connection_or_tool_cannot_add():
    host = connected_only_host()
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


def test_wifi_trust_network_lists_saved_untrusted_networks():
    h = Harness(WifiGroup, wifi, DemoHost())
    assert h.group.add_row.get_title() == "Trust Network…"
    assert h.group.add_row.get_visible() and h.group.add_row.get_sensitive()
    h.group.add_row.activate()
    dialog = h.group.dialog
    # Connected first, then by name; trusted and non-Wi-Fi ones left out.
    assert list(dialog.rows) == [HOME, CAFE, LIBRARY]
    assert dialog.rows[HOME].get_subtitle() == "Connected"
    assert dialog.rows[CAFE].get_subtitle() == ""
    assert h.host.root_calls == []


def test_wifi_trust_network_trusts_a_saved_network_that_is_not_connected():
    h = Harness(WifiGroup, wifi, DemoHost())
    trust(h, LIBRARY)
    h.wait()
    assert h.host.root_calls == [[wifi.TOOL, "add", LIBRARY]]
    assert titles(h.group) == ["Office", "Library"]
    assert h.group.rows[1].get_subtitle() == ""
    assert h.toasts == []


def test_wifi_trust_network_without_wifi_connection():
    host = DemoHost()
    host.active = None
    h = Harness(WifiGroup, wifi, host)
    assert h.group.add_row.get_sensitive()
    h.group.add_row.activate()
    assert list(h.group.dialog.rows) == [CAFE, HOME, LIBRARY]


def test_wifi_trust_network_hidden_when_every_saved_network_is_trusted():
    host = DemoHost()
    host.trusted = [HOME, OFFICE, CAFE, LIBRARY]
    h = Harness(WifiGroup, wifi, host)
    assert not h.group.add_row.get_visible()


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
    window.wifi.dialog.rows[HOME].activate()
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
