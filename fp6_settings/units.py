"""systemd units of the system and of the user: state and changes with
systemctl. A change of a system unit makes systemd ask polkit, which
shows the password dialog; no pkexec is needed. No GTK."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Unit:
    # False: no such unit on this phone.
    loaded: bool = False
    # Running, or for a timer: waiting for its next time.
    active: bool = False
    # A oneshot service that is running right now.
    activating: bool = False
    failed: bool = False
    # Started at boot or login.
    enabled: bool = False


def _systemctl(user):
    return ["systemctl", "--user"] if user else ["systemctl"]


def parse_show(text):
    """A Unit from `systemctl show -p LoadState -p ActiveState -p UnitFileState`."""
    values = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
    state = values.get("ActiveState", "")
    return Unit(
        loaded=values.get("LoadState") == "loaded",
        active=state == "active",
        activating=state == "activating",
        failed=state == "failed",
        enabled=values.get("UnitFileState") == "enabled",
    )


def query(host, name, user=False):
    properties = ["-p", "LoadState", "-p", "ActiveState", "-p", "UnitFileState"]
    return parse_show(host.run([*_systemctl(user), "show", name, *properties]).out)


def change(host, verb, name, user=False, flags=()):
    """`systemctl <verb> <flags> <name>`: start, stop, restart, enable or
    disable. Returns the host's Result."""
    return host.run([*_systemctl(user), verb, *flags, name], timeout=120)


def set_enabled(host, name, on, user=False):
    """Enable and start, or disable and stop."""
    return change(host, "enable" if on else "disable", name, user, flags=("--now",))
