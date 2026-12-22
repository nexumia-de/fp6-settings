"""Location: which apps may read the position (the location portal's
permission table, `flatpak permissions`) and the fake position of
fp6-fake-location (docs/settings.md). No GTK."""

import os
from dataclasses import dataclass, field

from fp6_settings import units

_CONFIG = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
FAKE_TOOL = os.path.expanduser("~/.local/bin/fp6-fake-location")
# The position FAKE_TOOL was last switched on with: "point LAT LON MIN
# MAX", or "route SECONDS" with the points in FAKE_ROUTE.
FAKE_STATE = os.path.join(_CONFIG, "fp6-fake-location", "state")
FAKE_ROUTE = os.path.join(_CONFIG, "fp6-fake-location", "route")
# User unit that keeps writing the fake position.
FAKE_UNIT = "fp6-fake-location.service"

_TABLE = ["location", "location"]
DENIED = "NONE"
# What the portal's dialog grants.
EXACT = "EXACT"


@dataclass(frozen=True)
class App:
    id: str
    name: str
    # The portal's accuracy: NONE, COUNTRY, CITY, NEIGHBORHOOD, STREET, EXACT.
    accuracy: str

    @property
    def allowed(self):
        return self.accuracy != DENIED


@dataclass
class State:
    # False: no flatpak command, so the table cannot be read.
    available: bool = False
    apps: list[App] = field(default_factory=list)
    fake_available: bool = False
    fake_on: bool = False
    # Arguments for `FAKE_TOOL on`, empty before a position was set.
    fake_args: list[str] = field(default_factory=list)


def parse_permissions(text):
    """{app id: accuracy} from `flatpak permissions location`: tab
    separated table, id, app, permissions ("EXACT,<last use>"), data.
    The row without an app id (programs outside Flatpak) is skipped."""
    apps = {}
    for line in text.splitlines():
        fields = line.split("\t")
        if len(fields) >= 4 and fields[:2] == _TABLE and fields[2]:
            apps[fields[2]] = fields[3].split(",")[0] or DENIED
    return apps


def parse_fake(text):
    """Arguments that switch the stored fake position on again."""
    words = (text or "").split()
    if len(words) == 5 and words[0] == "point":
        return words[1:]
    if len(words) == 2 and words[0] == "route":
        return ["route", FAKE_ROUTE, words[1]]
    return []


def load(host):
    listed = host.run(["flatpak", "permissions", "location"])
    apps = [
        App(app_id, host.app_name(app_id) or app_id, accuracy)
        for app_id, accuracy in parse_permissions(listed.out).items()
    ]
    return State(
        available=listed.ok,
        apps=sorted(apps, key=lambda app: app.name.casefold()),
        fake_available=host.executable(FAKE_TOOL),
        fake_on=units.query(host, FAKE_UNIT, user=True).active,
        fake_args=parse_fake(host.read(FAKE_STATE)),
    )


def set_allowed(host, app, on, accuracy=EXACT):
    """Let the app read the position with this accuracy, or not. The
    portal's own table: it answers from it without asking the user, and
    looks only when an app starts asking for the position."""
    accuracy = accuracy if on else DENIED
    return host.run(["flatpak", "permission-set", *_TABLE, app.id, accuracy, "0"])


def set_fake(host, state, on):
    """Give every app the stored fake position instead of the real one,
    or the real one again."""
    return host.run([FAKE_TOOL, "on", *state.fake_args] if on else [FAKE_TOOL, "off"], timeout=60)
