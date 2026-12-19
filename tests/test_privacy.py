from fp6_settings import privacy, wifi
from fp6_settings.demo import HOME, OFFICE, DemoHost


def test_parse_wifi_gives_device_and_connection():
    text = "qrtr0:gsm:aaa\nwlan0:wifi:bbb\nlo:loopback:\n"
    assert privacy.parse_wifi(text) == ("wlan0", "bbb")
    assert privacy.parse_wifi("wlan0:wifi:\n") == ("wlan0", None)
    assert privacy.parse_wifi("lo:loopback:\n") == (None, None)


def test_parse_default_send_takes_the_last_line():
    assert privacy.parse_default_send("[main]\ndhcp=internal\n")
    assert not privacy.parse_default_send("[connection]\nipv4.dhcp-send-hostname=0\n")
    text = "[connection]\nipv4.dhcp-send-hostname=0\n[connection-b]\nipv4.dhcp-send-hostname = 1\n"
    assert privacy.parse_default_send(text)
    # Another key that only ends the same way.
    assert privacy.parse_default_send("ipv6.dhcp-send-hostname=0\n")


def test_parse_send_falls_back_to_the_default():
    assert privacy.parse_send("1\n", False) and privacy.parse_send("yes", False)
    assert not privacy.parse_send("0\n", True) and not privacy.parse_send("no", True)
    assert privacy.parse_send("-1\n", True) and not privacy.parse_send("-1\n", False)
    assert not privacy.parse_send("", False)


def test_parse_bluetooth():
    assert privacy.parse_powered("Controller X (public)\n\tPowered: yes\n")
    assert privacy.parse_powered("\tPowered: no\n") is False
    assert privacy.parse_powered("No default controller available\n") is None
    assert privacy.parse_paired("Device A one\nDevice B two\nother\n") == 2


def test_load_on_an_untrusted_network():
    state = privacy.load(DemoHost())
    assert state.network == wifi.Network(HOME, "Home")
    assert state.random_address and state.quiet and not state.trusted
    assert not state.sends_name
    assert state.bluetooth and state.paired == 2


def test_load_reads_the_networks_own_value_and_trust():
    host = DemoHost()
    host.active = OFFICE
    host.send_name[OFFICE] = True
    host.assign = "0"
    state = privacy.load(host)
    assert state.trusted and state.sends_name and state.random_address is False


def test_load_without_wifi_filter_and_bluetooth():
    host = DemoHost()
    host.active = None
    host.quiet = False
    host.assign = None
    host.bluetooth = None
    state = privacy.load(host)
    assert state.network is None and not state.quiet
    assert state.random_address is None and state.bluetooth is None and state.paired == 0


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
