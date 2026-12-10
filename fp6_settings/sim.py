"""Active SIM: state and switching through fp6-sim (docs/settings.md).
The modem uses one of the two SIMs at a time; fp6-sim switches the slot,
keeps the choice for the next boot and restarts the modem. No GTK."""

import json
from dataclasses import dataclass

TOOL = "/usr/local/bin/fp6-sim"
# "1" or "2": the slot fp6-sim selects at boot.
SLOT_FILE = "/etc/fp6-sim-slot"
# fp6-sim's default without the file.
DEFAULT_SLOT = 2
# Slot, label, fp6-sim argument; in the order shown.
SLOTS = ((2, "eSIM", "esim"), (1, "Physical SIM", "physical"))
# ModemManager's placeholder for "no value".
_NONE = "--"
_TECHNOLOGY = {"lte": "4G", "5gnr": "5G", "umts": "3G", "hspa": "3G", "gsm": "2G"}


@dataclass
class State:
    # False: TOOL is not installed on this phone.
    available: bool = False
    slot: int = DEFAULT_SLOT
    # One line about the mobile network, "" when the modem gives none.
    network: str = ""


def parse_slot(text):
    value = (text or "").strip()
    return int(value) if value in ("1", "2") else DEFAULT_SLOT


def parse_network(text):
    """ "Operator · 5G · connected" from `mmcli -m any -J`; only these
    three values are read, the output also holds numbers and identifiers
    that must not leave it."""
    try:
        modem = json.loads(text)["modem"]
        generic = modem.get("generic", {})
        operator = modem.get("3gpp", {}).get("operator-name", _NONE)
        technologies = generic.get("access-technologies", [])
        state = generic.get("state", _NONE)
    except (ValueError, KeyError, TypeError, AttributeError):
        return ""
    if not isinstance(technologies, list):
        technologies = []
    known = [_TECHNOLOGY[t] for t in technologies if t in _TECHNOLOGY]
    # "5G" > "4G" as text too: the newest generation in use.
    parts = [operator, max(known, default=_NONE), state]
    return " · ".join(p for p in parts if isinstance(p, str) and p and p != _NONE)


def load(host):
    if not host.executable(TOOL):
        return State()
    return State(
        available=True,
        slot=parse_slot(host.read(SLOT_FILE)),
        network=parse_network(host.run(["mmcli", "-m", "any", "-J"]).out),
    )


def switch(host, slot):
    """Make `slot` the active SIM; asks for the root password. Takes up
    to a minute: fp6-sim waits for the modem."""
    argument = next(arg for number, _, arg in SLOTS if number == slot)
    return host.run_as_root([TOOL, argument])
