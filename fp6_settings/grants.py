"""File access: the files and folders that stay open to the apps they
were picked in, and their daily clean-up (fp6-doc-grants,
docs/settings.md). No GTK."""

import os
from dataclasses import dataclass, field

from fp6_settings import units

try:
    from fp6_settings.config import BINDIR
except ImportError:  # run from the source tree, config.py is not built
    BINDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "host")
# Installed with the app (host/fp6-doc-grants).
TOOL = os.path.join(BINDIR, "fp6-doc-grants")
# User unit that runs `TOOL clean` once a day.
TIMER = "fp6-doc-grants.timer"


@dataclass(frozen=True)
class Grant:
    id: str
    # The file or folder outside the sandbox.
    path: str
    # Names of the apps it is open to; empty if to none.
    apps: tuple[str, ...] = ()
    # The clean-up leaves it alone.
    kept: bool = False
    # One of its apps runs, so the clean-up skips it this time.
    running: bool = False
    # Where it is, for the user: its folder, the home directory as "~".
    folder: str = ""

    @property
    def name(self):
        return os.path.basename(self.path.rstrip("/")) or self.path


@dataclass
class State:
    # False: no fp6-doc-grants, or it cannot read the portal's list.
    available: bool = False
    timer: units.Unit = units.Unit()
    grants: list[Grant] = field(default_factory=list)


def parse_list(text):
    """Grants from `fp6-doc-grants list`, app ids in place of names: a
    line for each grant and app, tab separated: id, app, kept, app
    running, path. The lines of one id become one Grant, kept or running
    if any of its apps is."""
    grants = {}
    # Not splitlines(), which also breaks at characters a path may have.
    for line in text.split("\n"):
        fields = line.split("\t")
        if len(fields) != 5 or not fields[0] or not {fields[2], fields[3]} <= {"0", "1"}:
            continue
        grant_id, app, kept, running, path = fields
        old = grants.get(grant_id, Grant(grant_id, path))
        grants[grant_id] = Grant(
            grant_id,
            old.path,
            old.apps + ((app,) if app else ()),
            old.kept or kept == "1",
            old.running or running == "1",
        )
    return list(grants.values())


def folder(path, home):
    """The folder of `path` as shown: "~/Pictures" below `home`."""
    parent = os.path.dirname(path.rstrip("/")) or "/"
    home = home.rstrip("/")
    if home and (parent == home or parent.startswith(home + "/")):
        return "~" + parent[len(home) :]
    return parent


def load(host):
    available = host.executable(TOOL)
    listed = host.run([TOOL, "list"]) if available else None
    grants = [
        Grant(
            grant.id,
            grant.path,
            tuple(host.app_name(app) or app for app in grant.apps),
            grant.kept,
            grant.running,
            folder(grant.path, host.home),
        )
        for grant in (parse_list(listed.out) if listed else [])
    ]
    return State(
        available=bool(listed and listed.ok),
        timer=units.query(host, TIMER, user=True),
        grants=sorted(grants, key=lambda grant: (grant.name.casefold(), grant.id)),
    )


def set_daily(host, on):
    """Remove, once a day, every grant that is not kept and whose apps
    do not run; or stop doing so."""
    return units.set_enabled(host, TIMER, on, user=True)


def set_kept(host, grant, on):
    """Leave the grant out of the clean-up, or not. Remembered by app
    and path, so it holds when the same file is picked again."""
    return host.run([TOOL, "keep" if on else "unkeep", grant.id])


def remove(host, grant):
    """Close the file or folder to its apps now, also if it is kept or
    in use; an app gets it back when the user picks it again, and it is
    not kept then."""
    return host.run([TOOL, "remove", grant.id])
