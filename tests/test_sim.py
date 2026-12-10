import json

from fp6_settings import sim
from fp6_settings.demo import DemoHost


def modem(**generic):
    return json.dumps({"modem": {"3gpp": {"operator-name": "Example Mobile"}, "generic": generic}})


def test_parse_slot_falls_back_to_the_default():
    assert sim.parse_slot("1\n") == 1
    assert sim.parse_slot("2") == 2
    assert sim.parse_slot("7") == sim.DEFAULT_SLOT
    assert sim.parse_slot(None) == sim.DEFAULT_SLOT


def test_parse_network_shows_the_newest_technology():
    text = modem(state="connected", **{"access-technologies": ["lte", "5gnr"]})
    assert sim.parse_network(text) == "Example Mobile · 5G · connected"


def test_parse_network_leaves_out_missing_values():
    assert sim.parse_network(modem(state="searching")) == "Example Mobile · searching"
    text = json.dumps({"modem": {"3gpp": {"operator-name": "--"}, "generic": {"state": "--"}}})
    assert sim.parse_network(text) == ""


def test_parse_network_survives_other_output():
    for text in ("", "error: no modem", "[]", '{"modem": 1}', '{"modem": {"generic": []}}'):
        assert sim.parse_network(text) == ""


def test_load_and_switch():
    host = DemoHost()
    state = sim.load(host)
    assert state.available and state.slot == 2
    assert state.network == "Example Mobile · 5G · connected"
    assert sim.switch(host, 1).ok
    assert host.root_calls == [[sim.TOOL, "physical"]]
    assert sim.load(host).slot == 1


def test_load_without_tool():
    host = DemoHost()
    host.tools = set()
    assert sim.load(host) == sim.State()
