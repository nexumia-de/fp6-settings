"""Trusted Wi-Fi networks: state and changes through fp6-trusted-wlan
(docs/settings.md). The firewall opens SSH, KDE Connect, LocalSend and
AusweisApp only on Wi-Fi networks in its list. No GTK."""

from dataclasses import dataclass, field

TOOL = "/usr/local/sbin/fp6-trusted-wlan"
# One NetworkManager connection UUID per line, written by TOOL.
LIST = "/etc/fp6-trusted-wlan.conf"
# In TOOL's usage text since it takes a UUID after remove; the first
# version only knew the connected network.
_TAKES_UUID = "[uuid]"
# In TOOL's usage text if it also takes a UUID after add, so it can trust
# a network that is not connected.
_ADDS_UUID = "add [uuid]"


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

    @property
    def current_trusted(self):
        return self.current in self.trusted

    def removable(self, network):
        return self.takes_uuid or network == self.current

    def addable(self, network):
        """TOOL can trust `network` again right now."""
        return self.adds_uuid or network == self.current


def parse_list(text):
    """UUIDs in the list file."""
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def parse_active(text):
    """UUID of the first connected Wi-Fi device in the output of
    `nmcli -t -f DEVICE,TYPE,CON-UUID device status`, or None."""
    for line in text.splitlines():
        fields = line.split(":")
        if len(fields) == 3 and fields[1] == "wifi" and fields[2]:
            return fields[2]
    return None


def parse_names(text):
    """{uuid: name} from `nmcli -t -f UUID,NAME connection show`. nmcli
    escapes ":" and "\\" in values with a backslash."""
    names = {}
    for line in text.splitlines():
        uuid, sep, name = line.partition(":")
        if sep:
            names[uuid] = name.replace("\\:", ":").replace("\\\\", "\\")
    return names


def load(host):
    if not host.executable(TOOL):
        return State()
    # An unknown argument prints the usage and changes nothing.
    usage = host.run([TOOL, "--help"])
    active = parse_active(
        host.run(["nmcli", "-t", "-f", "DEVICE,TYPE,CON-UUID", "device", "status"]).out
    )
    names = parse_names(host.run(["nmcli", "-t", "-f", "UUID,NAME", "connection", "show"]).out)

    def network(uuid):
        return Network(uuid, names.get(uuid, "Deleted Network"))

    return State(
        available=True,
        takes_uuid=_TAKES_UUID in usage.out + usage.err,
        adds_uuid=_ADDS_UUID in usage.out + usage.err,
        current=network(active) if active else None,
        trusted=[network(uuid) for uuid in parse_list(host.read(LIST))],
    )


def add_current(host):
    """Trust the connected network; asks for the root password."""
    return host.run_as_root([TOOL, "add"])


def add(host, state, network):
    """Trust `network` again (Undo of remove); asks for the root
    password. Without a UUID TOOL trusts the connected network, which
    every version can; a UUID only goes to a version that takes one."""
    if state.adds_uuid:
        return host.run_as_root([TOOL, "add", network.uuid])
    return host.run_as_root([TOOL, "add"])


def remove(host, state, network):
    """Stop trusting `network`; asks for the root password. Without a
    UUID TOOL removes the connected network, which every version can."""
    if network == state.current:
        return host.run_as_root([TOOL, "remove"])
    return host.run_as_root([TOOL, "remove", network.uuid])
