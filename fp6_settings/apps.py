"""Apps: the daily update of the nexumia Flatpak apps and the document
portal that Flatpak apps need to start (docs/settings.md). No GTK."""

from dataclasses import dataclass

from fp6_settings import units

# User units.
UPDATES = "nexumia-apps-update.timer"
PORTAL = "xdg-document-portal.service"


@dataclass
class State:
    updates: units.Unit = units.Unit()
    portal: units.Unit = units.Unit()


def load(host):
    return State(
        updates=units.query(host, UPDATES, user=True),
        portal=units.query(host, PORTAL, user=True),
    )


def set_updates(host, on):
    return units.set_enabled(host, UPDATES, on, user=True)


def restart_portal(host):
    """Flatpak apps that do not start because the portal's mount is gone
    start again afterwards."""
    return units.change(host, "restart", PORTAL, user=True)
