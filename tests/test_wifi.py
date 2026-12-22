import pytest

from fp6_settings import wifi
from fp6_settings.demo import CAFE, HOME, LIBRARY, OFFICE, DemoHost


def test_parse_list_skips_blank_lines():
    assert wifi.parse_list("a\n\n  b  \n") == ["a", "b"]
    assert wifi.parse_list(None) == []


def test_parse_active_takes_the_connected_wifi_device():
    text = "wwan0:gsm:aaa\nwlan0:wifi:bbb\nlo:loopback:\n"
    assert wifi.parse_active(text) == "bbb"
    assert wifi.parse_active("wlan0:wifi:\n") is None
    assert wifi.parse_active("") is None


def test_parse_connections_unescapes_colons_and_backslashes():
    text = "u1:802-11-wireless:Home\nu2:vpn:Caf\\: A\\\\B\nbroken line\n"
    assert wifi.parse_connections(text) == [
        ("u1", "802-11-wireless", "Home"),
        ("u2", "vpn", "Caf: A\\B"),
    ]


def test_load_lists_trusted_networks_in_list_order():
    host = DemoHost()
    host.trusted = [OFFICE, HOME, "gone"]
    state = wifi.load(host)
    assert state.available and state.takes_uuid
    assert state.current == wifi.Network(HOME, "Home")
    assert state.current_trusted
    assert [n.name for n in state.trusted] == ["Office", "Home", "Deleted Network"]


def test_load_reads_escaped_names():
    host = DemoHost()
    host.active = CAFE
    assert wifi.load(host).current.name == "Café: Guests"


def test_load_without_wifi_and_without_tool():
    host = DemoHost()
    host.active = None
    state = wifi.load(host)
    assert state.current is None and not state.current_trusted
    assert [n.name for n in state.trusted] == ["Office"]
    host.tools = set()
    assert wifi.load(host) == wifi.State()


def test_add_and_remove_run_the_tool_as_root():
    host = DemoHost()
    host.adds_uuid = False
    state = wifi.load(host)
    assert wifi.add(host, state, state.current).ok
    state = wifi.load(host)
    assert state.current_trusted
    # The connected network without a UUID, another one with it.
    wifi.remove(host, state, state.current)
    wifi.remove(host, state, wifi.Network(OFFICE, "Office"))
    assert host.root_calls == [
        [wifi.TOOL, "add"],
        [wifi.TOOL, "remove"],
        [wifi.TOOL, "remove", OFFICE],
    ]
    assert wifi.load(host).trusted == []


def test_first_tool_version_can_only_remove_the_connected_network():
    host = DemoHost()
    host.takes_uuid = False
    host.trusted = [OFFICE, HOME]
    state = wifi.load(host)
    assert not state.takes_uuid
    assert state.removable(state.current)
    assert not state.removable(wifi.Network(OFFICE, "Office"))


def test_tool_that_adds_by_uuid_can_trust_any_network_again():
    state = wifi.load(DemoHost())
    assert state.adds_uuid
    assert state.addable(wifi.Network(OFFICE, "Office"))


def test_tool_that_removes_but_not_adds_by_uuid():
    host = DemoHost()
    host.adds_uuid = False
    state = wifi.load(host)
    assert state.takes_uuid and not state.adds_uuid
    assert state.addable(state.current)
    assert not state.addable(wifi.Network(OFFICE, "Office"))


def test_load_lists_saved_wifi_networks_only():
    state = wifi.load(DemoHost())
    assert [n.name for n in state.saved] == ["Home", "Office", "Café: Guests", "Library"]


def test_untrusted_puts_the_connected_network_first_then_by_name():
    host = DemoHost()
    host.active = LIBRARY
    state = wifi.load(host)
    assert [n.name for n in state.untrusted] == ["Library", "Café: Guests", "Home"]
    wifi.add(host, state, wifi.Network(CAFE, "Café: Guests"))
    assert host.root_calls == [[wifi.TOOL, "add", CAFE]]
    assert CAFE in host.trusted


def test_untrusted_without_add_by_uuid_is_the_connected_network_only():
    host = DemoHost()
    host.adds_uuid = False
    assert wifi.load(host).untrusted == [wifi.Network(HOME, "Home")]
    host.active = None
    assert wifi.load(host).untrusted == []


def test_first_tool_version_does_not_change_another_network_than_the_shown_one():
    host = DemoHost()
    host.takes_uuid = False
    host.trusted = [HOME, CAFE]
    state = wifi.load(host)
    # The phone changes the network after the state was read.
    host.active = CAFE
    for change in (wifi.add, wifi.remove):
        with pytest.raises(wifi.NotConnected):
            change(host, state, state.current)
    assert host.root_calls == [] and host.trusted == [HOME, CAFE]


def test_remove_uses_the_uuid_when_the_network_is_no_longer_connected():
    host = DemoHost()
    host.trusted = [HOME, CAFE]
    state = wifi.load(host)
    host.active = CAFE
    assert wifi.remove(host, state, state.current).ok
    assert host.root_calls == [[wifi.TOOL, "remove", HOME]]
    assert host.trusted == [CAFE]
