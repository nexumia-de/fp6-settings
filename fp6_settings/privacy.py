"""Privacy: what the connected Wi-Fi network and devices nearby learn
about the phone (docs/settings.md). Read from NetworkManager, the
firewall's files and BlueZ; the one change is NetworkManager's own
setting of the connection. No GTK."""

from dataclasses import dataclass

from fp6_settings import nm_config, wifi

# The kernel's files about a network device: its address and where that is
# from (addr_assign_type in Documentation/ABI: 0 the device's own, 1 made up
# by the driver at boot, 3 set by software).
_DEVICE = "/sys/class/net/{device}/{file}"
_SET = 3
_SEND = ("ipv4.dhcp-send-hostname", "ipv6.dhcp-send-hostname")
_YES = ("1", "yes", "true")
_NO = ("0", "no", "false")


@dataclass
class State:
    # The connected Wi-Fi network, or None.
    network: wifi.Network | None = None
    # This network sees another address of the phone than other networks do.
    # None: not known (not connected, or the kernel does not say).
    per_network_address: bool | None = None
    # The network's DHCP server is told the phone's name.
    sends_name: bool = True
    # The firewall drops the phone's announcements outside trusted Wi-Fi.
    quiet: bool = False
    trusted: bool = False
    # None: no Bluetooth on this phone.
    bluetooth: bool | None = None
    paired: int = 0


def parse_per_network(assign, address):
    """Whether the device's address is one NetworkManager made for this
    network, from the two files in _DEVICE; None if they say nothing.
    "Set by software" alone does not mean random: after scanning with a
    random address NetworkManager sets the device's own one again. A
    made-up address has the "locally administered" bit, a maker's not."""
    try:
        local = bool(int((address or "").strip().split(":")[0], 16) & 2)
        return int(assign or "") == _SET and local
    except ValueError:
        return None


def parse_sends(text, config, device):
    """Whether the DHCP server is told the phone's name over IPv4 or IPv6,
    from `nmcli -t -f <_SEND> connection show`: 1/yes, 0/no, or -1 for the
    default in `config`, else NetworkManager's own (it tells)."""
    own = dict(line.split(":", 1) for line in text.splitlines() if ":" in line)

    def sends(key):
        for value in (own.get(key, "").strip(), nm_config.connection_default(config, key, device)):
            if value in _YES or value in _NO:
                return value in _YES
        return True

    return any(sends(key) for key in _SEND)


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
    device, uuid = wifi.parse_device(
        host.run(["nmcli", "-t", "-f", "DEVICE,TYPE,CON-UUID", "device", "status"]).out
    )
    state = State(quiet=host.read(wifi.FILTER) is not None)
    if uuid:
        state.per_network_address = parse_per_network(
            host.read(_DEVICE.format(device=device, file="addr_assign_type")),
            host.read(_DEVICE.format(device=device, file="address")),
        )
        shown = host.run(["nmcli", "-t", "-f", "UUID,TYPE,NAME", "connection", "show"]).out
        names = {found: name for found, _, name in wifi.parse_connections(shown)}
        state.network = wifi.Network(uuid, names.get(uuid, "Deleted Network"))
        state.trusted = uuid in wifi.parse_list(host.read(wifi.LIST))
        state.sends_name = parse_sends(
            host.run(
                ["nmcli", "-t", "-f", ",".join(_SEND), "connection", "show", "uuid", uuid]
            ).out,
            host.run(["NetworkManager", "--print-config"]).out,
            device,
        )
    state.bluetooth = parse_powered(host.run(["bluetoothctl", "show"], timeout=5).out)
    if state.bluetooth is not None:
        state.paired = parse_paired(host.run(["bluetoothctl", "devices", "Paired"], timeout=5).out)
    return state


def set_send_name(host, network, on):
    """Tell this network's DHCP server the phone's name, or not; acts
    when the phone next connects to it."""
    value = "yes" if on else "no"
    settings = [word for key in _SEND for word in (key, value)]
    return host.run(["nmcli", "connection", "modify", "uuid", network.uuid, *settings])
