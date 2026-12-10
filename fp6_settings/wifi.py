"""Trusted Wi-Fi networks: state and changes through fp6-trusted-wlan
(docs/settings.md). The firewall opens SSH, KDE Connect, LocalSend and
AusweisApp only on Wi-Fi networks in its list. No GTK."""

from dataclasses import dataclass, field

TOOL = "/usr/local/sbin/fp6-trusted-wlan"
# One NetworkManager connection UUID per line, written by TOOL.
LIST = "/etc/fp6-trusted-wlan.conf"


@dataclass(frozen=True)
class Network:
    uuid: str
    name: str


@dataclass
class State:
    # False: TOOL is not installed on this phone.
    available: bool = False
    # The Wi-Fi network connected right now.
    current: Network | None = None
    current_trusted: bool = False
    # Trusted networks other than the current one.
    others: list[Network] = field(default_factory=list)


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
    trusted = parse_list(host.read(LIST))
    active = parse_active(
        host.run(["nmcli", "-t", "-f", "DEVICE,TYPE,CON-UUID", "device", "status"]).out
    )
    names = parse_names(host.run(["nmcli", "-t", "-f", "UUID,NAME", "connection", "show"]).out)

    def network(uuid):
        return Network(uuid, names.get(uuid, "Deleted Network"))

    return State(
        available=True,
        current=network(active) if active else None,
        current_trusted=active in trusted,
        others=[network(uuid) for uuid in trusted if uuid != active],
    )


def set_trusted(host, trusted):
    """Trust the connected network or stop trusting it; asks for the
    root password."""
    return host.run_as_root([TOOL, "add" if trusted else "remove"])
