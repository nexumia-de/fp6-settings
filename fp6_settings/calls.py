"""Calls: the VoLTE service imsd, the earpiece router and the microphone
gain (docs/settings.md). No GTK."""

from dataclasses import dataclass

from fp6_settings import units

IMSD = "imsd.service"
# User unit: moves call audio to the earpiece.
EARPIECE = "earpiece-router.service"
# Sets GAIN in ENV and restarts imsd (host/fp6-call-gain in this repository).
GAIN_TOOL = "/usr/local/sbin/fp6-call-gain"
# Read by imsd.service; GAIN=<factor> is imsd's microphone gain.
ENV = "/etc/imsd.env"
# imsd's gain without the file.
DEFAULT_GAIN = 10
GAINS = tuple(range(1, 11))


@dataclass
class State:
    imsd: units.Unit = units.Unit()
    earpiece: units.Unit = units.Unit()
    # False: GAIN_TOOL is not installed on this phone.
    gain_available: bool = False
    gain: int = DEFAULT_GAIN


def parse_gain(text):
    """GAIN from the environment file; the default if it is missing or
    not one of GAINS."""
    for line in (text or "").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key == "GAIN" and value.strip().isdigit() and int(value) in GAINS:
            return int(value)
    return DEFAULT_GAIN


def load(host):
    return State(
        imsd=units.query(host, IMSD),
        earpiece=units.query(host, EARPIECE, user=True),
        gain_available=host.executable(GAIN_TOOL),
        gain=parse_gain(host.read(ENV)),
    )


def repair_volte(host):
    """Restart imsd: VoLTE registers again. Asks for the root password;
    calls fail for a few seconds."""
    return units.change(host, "restart", IMSD)


def set_earpiece(host, on):
    return units.set_enabled(host, EARPIECE, on, user=True)


def set_gain(host, gain):
    """Asks for the root password; the tool restarts imsd."""
    return host.run_as_root([GAIN_TOOL, str(gain)])
