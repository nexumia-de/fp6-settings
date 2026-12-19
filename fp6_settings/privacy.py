"""Privacy: what the connected Wi-Fi network and devices nearby learn
about the phone (docs/settings.md). Read from NetworkManager, the
firewall's files and BlueZ; the one change is NetworkManager's own
setting of the connection. No GTK."""

from dataclasses import dataclass

from fp6_settings import wifi

# 0: the device's own address; 1 and 3: a random one, or one set by
# NetworkManager for this network (Documentation/ABI, addr_assign_type).
_ASSIGN = "/sys/class/net/{device}/addr_assign_type"
_SEND = "ipv4.dhcp-send-hostname"


@dataclass
class State:
    # The connected Wi-Fi network, or None.
    network: wifi.Network | None = None
    # None: not known (no Wi-Fi device, or the kernel does not say).
    random_address: bool | None = None
    # The network's DHCP server is told the phone's name.
    sends_name: bool = True
    # The firewall drops the phone's announcements outside trusted Wi-Fi.
    quiet: bool = False
    trusted: bool = False
    # None: no Bluetooth on this phone.
    bluetooth: bool | None = None
    paired: int = 0


def parse_wifi(text):
    """(device, connection UUID) of the first Wi-Fi device in the output
    of `nmcli -t -f DEVICE,TYPE,CON-UUID device status`; the UUID is None
    without a connection, both without a device."""
    for line in text.splitlines():
        fields = line.split(":")
        if len(fields) == 3 and fields[1] == "wifi":
            return fields[0], fields[2] or None
    return None, None


def parse_default_send(text):
    """What `NetworkManager --print-config` sets for connections that do
    not say whether to send the name; True (NetworkManager's own default)
    without a line. The last line counts."""
    send = True
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() == _SEND:
            send = value.strip() not in ("0", "false", "no")
    return send


def parse_send(text, default):
    """The connection's value from `nmcli -g ipv4.dhcp-send-hostname`:
    1/yes, 0/no, or -1 for the default."""
    value = text.strip()
    if value in ("1", "yes", "true"):
        return True
    if value in ("0", "no", "false"):
        return False
    return default


def parse_powered(text):
    """`bluetoothctl show`: True/False, None without a controller."""
    for line in text.splitlines():
        key, sep, value = line.strip().partition(":")
        if sep and key == "Powered":
            return value.strip() == "yes"
    return None


def parse_paired(text):
    """Number of devices in `bluetoothctl devices Paired`."""
    return sum(1 for line in text.splitlines() if line.startswith("Device "))


def load(host):
    device, uuid = parse_wifi(
        host.run(["nmcli", "-t", "-f", "DEVICE,TYPE,CON-UUID", "device", "status"]).out
    )
    state = State(quiet=host.read(wifi.FILTER) is not None)
    if device:
        assign = (host.read(_ASSIGN.format(device=device)) or "").strip()
        state.random_address = assign in ("1", "3") if assign else None
    if uuid:
        shown = host.run(["nmcli", "-t", "-f", "UUID,TYPE,NAME", "connection", "show"]).out
        names = {found: name for found, _, name in wifi.parse_connections(shown)}
        state.network = wifi.Network(uuid, names.get(uuid, "Deleted Network"))
        state.trusted = uuid in wifi.parse_list(host.read(wifi.LIST))
        default = parse_default_send(host.run(["NetworkManager", "--print-config"]).out)
        state.sends_name = parse_send(
            host.run(["nmcli", "-g", _SEND, "connection", "show", "uuid", uuid]).out, default
        )
    state.bluetooth = parse_powered(host.run(["bluetoothctl", "show"], timeout=5).out)
    if state.bluetooth is not None:
        state.paired = parse_paired(host.run(["bluetoothctl", "devices", "Paired"], timeout=5).out)
    return state


def set_send_name(host, network, on):
    """Tell this network's DHCP server the phone's name, or not; acts
    when the phone next connects to it."""
    value = "yes" if on else "no"
    return host.run(
        ["nmcli", "connection", "modify", "uuid", network.uuid]
        + [_SEND, value, "ipv6.dhcp-send-hostname", value]
    )
