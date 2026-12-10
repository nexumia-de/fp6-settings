"""Android: the Waydroid container (docs/settings.md). No GTK."""

from dataclasses import dataclass

from fp6_settings import units

CONTAINER = "waydroid-container.service"


@dataclass
class State:
    container: units.Unit = units.Unit()


def load(host):
    return State(container=units.query(host, CONTAINER))


def set_running(host, on):
    """Start or stop the container now, without changing whether it
    starts at boot. Asks for the root password."""
    return units.change(host, "start" if on else "stop", CONTAINER)


def set_autostart(host, on):
    """Start at boot or not, without starting or stopping it now. Asks
    for the root password."""
    return units.change(host, "enable" if on else "disable", CONTAINER)
