"""Backup: the daily restic backup run by fp6-backup.service
(docs/settings.md). No GTK."""

from dataclasses import dataclass

from fp6_settings import units

SERVICE = "fp6-backup.service"
TIMER = "fp6-backup.timer"
# Touched by the backup after a successful run.
LAST_SUCCESS = "/var/lib/fp6-backup/last-success"


@dataclass
class State:
    service: units.Unit = units.Unit()
    timer: units.Unit = units.Unit()
    # Seconds since the epoch of the last successful run, or None.
    last_success: float | None = None

    @property
    def status(self):
        """One line about the last run."""
        if self.service.activating:
            return "Running…"
        if self.service.failed:
            return "The last run failed"
        if not self.timer.active:
            return "The daily backup is switched off"
        return "Runs daily"


def load(host):
    return State(
        service=units.query(host, SERVICE),
        timer=units.query(host, TIMER),
        last_success=host.mtime(LAST_SUCCESS),
    )


def start(host):
    """Start a backup now and return at once; it runs for minutes. Asks
    for the root password."""
    return units.change(host, "start", SERVICE, flags=("--no-block",))
