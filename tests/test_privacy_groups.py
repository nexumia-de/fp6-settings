"""The Privacy and Location groups."""

import pytest
from phosh_toolkit.testing import run_until

from fp6_settings import location, privacy
from fp6_settings.demo import HOME, OFFICE, DemoHost
from fp6_settings.location_group import LocationGroup
from fp6_settings.privacy_group import PrivacyGroup
from fp6_settings.wifi_group import WifiGroup

pytestmark = pytest.mark.usefixtures("display")


class Harness:
    """A group with the window's part: toasts are recorded and a change
    reloads the group."""

    def __init__(self, group_class, module, host=None):
        self.host = host or DemoHost()
        self.module = module
        self.toasts = []
        self.changes = 0
        self.group = group_class(self.host, self.toasts.append, self.changed)
        self.group.show(module.load(self.host))

    def changed(self):
        self.changes += 1
        self.group.show(self.module.load(self.host))

    def wait(self, changes=1):
        run_until(lambda: self.changes >= changes)


def test_privacy_rows_on_an_untrusted_network():
    h = Harness(PrivacyGroup, privacy)
    assert h.group.address.get_subtitle() == "A different one for each network"
    assert h.group.name.get_sensitive() and not h.group.name.get_active()
    assert h.group.visible.get_subtitle() == "No, this network is not trusted"
    assert h.group.bluetooth.get_subtitle().startswith("On, 2 paired devices")
    assert h.host.user_calls == []


def test_privacy_rows_on_a_trusted_network_and_without_the_filter():
    host = DemoHost()
    host.active = OFFICE
    host.assign = "0"
    host.paired = 1
    h = Harness(PrivacyGroup, privacy, host)
    assert h.group.address.get_subtitle() == "The same one in every network"
    assert h.group.visible.get_subtitle() == "Yes, this network is trusted"
    assert "1 paired device;" in h.group.bluetooth.get_subtitle()
    host.quiet = False
    h.changed()
    assert h.group.visible.get_subtitle() == "In every network"


def test_privacy_without_wifi_and_bluetooth():
    host = DemoHost()
    host.active = None
    host.bluetooth = None
    h = Harness(PrivacyGroup, privacy, host)
    assert not h.group.name.get_sensitive() and not h.group.name.get_active()
    assert h.group.address.get_subtitle() == "Not connected to Wi-Fi"
    assert h.group.name.get_subtitle() == "Not connected to Wi-Fi"
    assert h.group.visible.get_subtitle() == "Only in trusted Wi-Fi networks"
    assert h.group.bluetooth.get_subtitle() == "Not available"
    host.bluetooth = False
    h.changed()
    assert h.group.bluetooth.get_subtitle() == "Off"


def test_privacy_switch_sets_the_connected_network():
    h = Harness(PrivacyGroup, privacy)
    h.group.name.set_active(True)
    h.wait()
    assert set(h.host.send_name) == {HOME} and all(h.host.send_name[HOME].values())
    assert h.group.name.get_active() and h.toasts == []


def test_wifi_description_names_the_filter():
    from fp6_settings import wifi

    host = DemoHost()
    h = Harness(WifiGroup, wifi, host)
    assert h.group.get_description().endswith(
        "connections, and other devices find the phone, only on trusted Wi-Fi networks"
    )
    host.quiet = False
    h.changed()
    assert h.group.get_description().endswith("connections only on trusted Wi-Fi networks")


def test_location_lists_apps_and_the_fake_switch():
    h = Harness(LocationGroup, location)
    assert [row.get_title() for row in h.group.rows] == ["Chat", "Maps", "org.example.Weather"]
    assert [row.get_active() for row in h.group.rows] == [False, True, True]
    assert h.group.fake.get_sensitive() and not h.group.fake.get_active()
    assert h.host.user_calls == []


def test_location_app_switch_denies_and_allows():
    h = Harness(LocationGroup, location)
    h.group.app_rows["org.example.Maps"].set_active(False)
    h.wait()
    assert h.host.location["org.example.Maps"] == "NONE"
    assert not h.group.app_rows["org.example.Maps"].get_active()
    h.group.app_rows["org.example.Chat"].set_active(True)
    h.wait(2)
    assert h.host.location["org.example.Chat"] == "EXACT"
    assert h.toasts == []


def test_location_app_switched_off_and_on_keeps_its_accuracy():
    h = Harness(LocationGroup, location)
    h.group.app_rows["org.example.Weather"].set_active(False)
    h.wait()
    assert h.host.location["org.example.Weather"] == "NONE"
    h.group.app_rows["org.example.Weather"].set_active(True)
    h.wait(2)
    assert h.host.location["org.example.Weather"] == "CITY"


def test_location_fake_switch_and_missing_position():
    h = Harness(LocationGroup, location)
    h.group.fake.set_active(True)
    h.wait()
    assert h.group.fake.get_active()
    assert h.host.user_calls == [[location.FAKE_TOOL, "on", "48.1", "11.5", "5", "10"]]
    host = DemoHost()
    host.fake_state = None
    h = Harness(LocationGroup, location, host)
    assert not h.group.fake.get_sensitive()
    assert "fp6-fake-location on LAT LON" in h.group.fake.get_subtitle()


def test_location_without_flatpak_or_apps():
    host = DemoHost()
    host.location = {}
    h = Harness(LocationGroup, location, host)
    assert [row.get_title() for row in h.group.rows] == ["No App Asked for the Position"]
    host.flatpak = False
    host.tools = set()
    h.changed()
    assert [row.get_title() for row in h.group.rows] == ["Not Available"]
    assert not h.group.fake.get_sensitive()
