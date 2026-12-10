from fp6_settings import wifi
from fp6_settings.demo import CAFE, HOME, OFFICE, DemoHost


def test_parse_list_skips_blank_lines():
    assert wifi.parse_list("a\n\n  b  \n") == ["a", "b"]
    assert wifi.parse_list(None) == []


def test_parse_active_takes_the_connected_wifi_device():
    text = "wwan0:gsm:aaa\nwlan0:wifi:bbb\nlo:loopback:\n"
    assert wifi.parse_active(text) == "bbb"
    assert wifi.parse_active("wlan0:wifi:\n") is None
    assert wifi.parse_active("") is None


def test_parse_names_unescapes_colons_and_backslashes():
    text = "u1:Home\nu2:Caf\\: A\\\\B\nbroken line\n"
    assert wifi.parse_names(text) == {"u1": "Home", "u2": "Caf: A\\B"}


def test_load_splits_current_and_other_trusted_networks():
    host = DemoHost()
    host.trusted = [OFFICE, HOME, "gone"]
    state = wifi.load(host)
    assert state.available
    assert state.current == wifi.Network(HOME, "Home")
    assert state.current_trusted
    assert [n.name for n in state.others] == ["Office", "Deleted Network"]


def test_load_reads_escaped_names():
    host = DemoHost()
    host.active = CAFE
    assert wifi.load(host).current.name == "Café: Guests"


def test_load_without_wifi_and_without_tool():
    host = DemoHost()
    host.active = None
    state = wifi.load(host)
    assert state.current is None and not state.current_trusted
    host.tools = set()
    assert wifi.load(host) == wifi.State()


def test_set_trusted_runs_the_tool_as_root():
    host = DemoHost()
    assert wifi.set_trusted(host, True).ok
    assert wifi.load(host).current_trusted
    wifi.set_trusted(host, False)
    assert host.root_calls == [[wifi.TOOL, "add"], [wifi.TOOL, "remove"]]
    assert not wifi.load(host).current_trusted
