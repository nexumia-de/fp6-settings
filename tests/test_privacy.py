from fp6_settings import privacy, wifi
from fp6_settings.demo import HOME, OFFICE, DemoHost

V4 = "ipv4.dhcp-send-hostname"
V6 = "ipv6.dhcp-send-hostname"


def test_parse_per_network_needs_a_made_up_address_set_by_software():
    assert privacy.parse_per_network("3\n", "02:00:5e:00:53:01\n") is True
    # Scanning used a random address, then the device's own was set again.
    assert privacy.parse_per_network("3\n", "00:00:5e:00:53:01\n") is False
    # Made up by the driver at boot, or the device's own.
    assert privacy.parse_per_network("1\n", "02:00:5e:00:53:01\n") is False
    assert privacy.parse_per_network("0\n", "02:00:5e:00:53:01\n") is False
    for assign, address in ((None, "02:00:5e:00:53:01"), ("3", None), ("3", "")):
        assert privacy.parse_per_network(assign, address) is None


def test_parse_sends_the_networks_own_value_wins():
    config = f"[connection]\n{V4}=0\n{V6}=0\n"
    assert not privacy.parse_sends(f"{V4}:-1\n{V6}:-1\n", config, "wlan0")
    assert privacy.parse_sends(f"{V4}:1\n{V6}:1\n", config, "wlan0")
    assert not privacy.parse_sends(f"{V4}:no\n{V6}:no\n", "", "wlan0")
    # NetworkManager's own default.
    assert privacy.parse_sends(f"{V4}:-1\n{V6}:-1\n", "", "wlan0")
    assert privacy.parse_sends("", "", "wlan0")


def test_parse_sends_is_true_if_only_one_protocol_tells():
    assert privacy.parse_sends(f"{V4}:0\n{V6}:-1\n", "", "wlan0")
    assert privacy.parse_sends(f"{V4}:-1\n{V6}:-1\n", f"[connection]\n{V4}=0\n", "wlan0")
    assert privacy.parse_sends(f"{V4}:1\n{V6}:0\n", "", "wlan0")


def test_parse_bluetooth():
    assert privacy.parse_powered("Controller X (public)\n\tPowered: yes\n")
    assert privacy.parse_powered("\tPowered: no\n") is False
    assert privacy.parse_powered("No default controller available\n") is None
    assert privacy.parse_paired("Device A one\nDevice B two\nother\n") == 2


def test_load_on_an_untrusted_network():
    state = privacy.load(DemoHost())
    assert state.network == wifi.Network(HOME, "Home")
    assert state.per_network_address and state.quiet and not state.trusted
    assert not state.sends_name
    assert state.bluetooth and state.paired == 2


def test_load_reads_the_networks_own_value_and_trust():
    host = DemoHost()
    host.active = OFFICE
    host.send_name[OFFICE] = {V4: True, V6: True}
    host.assign = "0"
    state = privacy.load(host)
    assert state.trusted and state.sends_name and state.per_network_address is False


def test_load_without_wifi_filter_and_bluetooth():
    host = DemoHost()
    host.active = None
    host.quiet = False
    host.bluetooth = None
    state = privacy.load(host)
    assert state.network is None and not state.quiet
    assert state.per_network_address is None and state.bluetooth is None and state.paired == 0


def test_set_send_name_changes_the_connection():
    host = DemoHost()
    network = privacy.load(host).network
    assert privacy.set_send_name(host, network, True).ok
    assert host.user_calls == [
        ["nmcli", "connection", "modify", "uuid", HOME]
        + ["ipv4.dhcp-send-hostname", "yes", "ipv6.dhcp-send-hostname", "yes"]
    ]
    assert privacy.load(host).sends_name
    privacy.set_send_name(host, network, False)
    assert not privacy.load(host).sends_name


def test_wifi_state_knows_the_filter():
    host = DemoHost()
    assert wifi.load(host).quiet
    host.quiet = False
    assert not wifi.load(host).quiet
