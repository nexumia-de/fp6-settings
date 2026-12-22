"""Trusted Wi-Fi networks: state and changes through fp6-trusted-wlan
(docs/settings.md). The firewall opens SSH, KDE Connect, LocalSend and
AusweisApp only on Wi-Fi networks in its list. No GTK."""

from dataclasses import dataclass, field

TOOL = "/usr/local/sbin/fp6-trusted-wlan"
# One NetworkManager connection UUID per line, written by TOOL.
LIST = "/etc/fp6-trusted-wlan.conf"
# Present when the firewall also drops what the phone sends to announce
# itself (KDE Connect, mDNS, LLMNR, LocalSend) outside trusted Wi-Fi.
FILTER = "/etc/nftables.d/06_untrusted_out.nft"
# In TOOL's usage text since it takes a UUID after remove; the first
# version only knew the connected network.
_TAKES_UUID = "[uuid]"
# In TOOL's usage text if it also takes a UUID after add, so it can trust
# a network that is not connected.
_ADDS_UUID = "add [uuid]"
# NetworkManager's connection type of a Wi-Fi network.
WIFI_TYPE = "802-11-wireless"


class NotConnected(Exception):
    """TOOL can change the named network only while it is connected."""

    # An expected failure: phosh_toolkit.tasks logs only errors without a
    # kind, and the network's name stays out of the log.
    kind = "not-connected"


@dataclass(frozen=True)
class Network:
    uuid: str
    name: str


@dataclass
class State:
    # False: TOOL is not installed on this phone.
    available: bool = False
    # TOOL can remove a network that is not connected.
    takes_uuid: bool = False
    # TOOL can trust a network that is not connected.
    adds_uuid: bool = False
    # The Wi-Fi network connected right now.
    current: Network | None = None
    # In the order of the list.
    trusted: list[Network] = field(default_factory=list)
    # FILTER is installed.
    quiet: bool = False
    # Every saved Wi-Fi connection, in nmcli's order.
    saved: list[Network] = field(default_factory=list)

    @property
    def current_trusted(self):
        return self.current in self.trusted

    def removable(self, network):
        return self.takes_uuid or network == self.current

    def addable(self, network):
        """TOOL can trust `network` again right now."""
        return self.adds_uuid or network == self.current

    @property
    def untrusted(self):
        """Saved networks TOOL can trust right now: the connected one
        first, then the others by name if TOOL takes a UUID after add."""
        candidates = [n for n in self.saved if n not in self.trusted and self.addable(n)]
        return sorted(candidates, key=lambda n: (n != self.current, n.name.casefold()))


def parse_list(text):
    """UUIDs in the list file."""
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def parse_device(text):
    """(device, connection UUID) of the first connected Wi-Fi device in
    the output of `nmcli -t -f DEVICE,TYPE,CON-UUID device status`, or
    (None, None)."""
    for line in text.splitlines():
        fields = line.split(":")
        if len(fields) == 3 and fields[1] == "wifi" and fields[2]:
            return fields[0], fields[2]
    return None, None


def parse_active(text):
    """The UUID of parse_device, or None."""
    return parse_device(text)[1]


def parse_connections(text):
    """[(uuid, type, name)] from `nmcli -t -f UUID,TYPE,NAME connection
    show`. nmcli escapes ":" and "\\" in values with a backslash; UUIDs
    and types contain neither."""
    connections = []
    for line in text.splitlines():
        fields = line.split(":", 2)
        if len(fields) == 3:
            uuid, kind, name = fields
            connections.append((uuid, kind, name.replace("\\:", ":").replace("\\\\", "\\")))
    return connections


def _active(host):
    """The UUID of the network connected right now, or None."""
    status = host.run(["nmcli", "-t", "-f", "DEVICE,TYPE,CON-UUID", "device", "status"])
    return parse_active(status.out)


def load(host):
    if not host.executable(TOOL):
        return State()
    # An unknown argument prints the usage and changes nothing.
    usage = host.run([TOOL, "--help"])
    active = _active(host)
    connections = parse_connections(
        host.run(["nmcli", "-t", "-f", "UUID,TYPE,NAME", "connection", "show"]).out
    )
    names = {uuid: name for uuid, _, name in connections}

    def network(uuid):
        return Network(uuid, names.get(uuid, "Deleted Network"))

    return State(
        available=True,
        takes_uuid=_TAKES_UUID in usage.out + usage.err,
        adds_uuid=_ADDS_UUID in usage.out + usage.err,
        current=network(active) if active else None,
        trusted=[network(uuid) for uuid in parse_list(host.read(LIST))],
        saved=[Network(uuid, name) for uuid, kind, name in connections if kind == WIFI_TYPE],
        quiet=host.read(FILTER) is not None,
    )


def _connected(host, network):
    """`network` is the connected one now, not when the state was read: an
    Undo toast or a row can be older than the connection."""
    return _active(host) == network.uuid


def add(host, state, network):
    """Trust `network` (a saved one, or again as Undo of remove); asks
    for the root password. A UUID only goes to a version that takes one;
    without it TOOL trusts whatever is connected, so `network` must be."""
    if state.adds_uuid:
        return host.run_as_root([TOOL, "add", network.uuid])
    if not _connected(host, network):
        raise NotConnected(network.name)
    return host.run_as_root([TOOL, "add"])


def remove(host, state, network):
    """Stop trusting `network`; asks for the root password. Without a
    UUID TOOL removes the connected network, which every version can."""
    if _connected(host, network):
        return host.run_as_root([TOOL, "remove"])
    if not state.takes_uuid:
        raise NotConnected(network.name)
    return host.run_as_root([TOOL, "remove", network.uuid])
