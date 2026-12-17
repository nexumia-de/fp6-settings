"""The groups of the settings that are systemd units and files."""

import pytest
from phosh_toolkit.testing import run_until

from fp6_settings import android, apps, backup, calls
from fp6_settings.android_group import AndroidGroup
from fp6_settings.apps_group import AppsGroup
from fp6_settings.backup_group import BackupGroup, when
from fp6_settings.calls_group import CallsGroup
from fp6_settings.demo import DemoHost

pytestmark = pytest.mark.usefixtures("display")


class Harness:
    """A group with the window's part: toasts are recorded and a change
    reloads the group."""

    def __init__(self, group_class, module, host=None):
        self.host = host or DemoHost()
        self.module = module
        self.toasts = []
        self.changes = 0
        self.group = group_class(self.host, self.toasts.append, self.changed)
        self.group.show(module.load(self.host))

    def changed(self):
        self.changes += 1
        self.group.show(self.module.load(self.host))

    def wait(self, changes=1):
        run_until(lambda: self.changes >= changes)


def test_showing_a_state_runs_no_command():
    for group_class, module in (
        (CallsGroup, calls),
        (BackupGroup, backup),
        (AndroidGroup, android),
        (AppsGroup, apps),
    ):
        h = Harness(group_class, module)
        assert h.host.unit_calls == [] and h.host.root_calls == []
        assert not h.group.busy


def test_calls_repair_restarts_imsd_and_says_so():
    h = Harness(CallsGroup, calls)
    h.group.repair.activate()
    assert not h.group.get_sensitive()
    h.wait()
    assert h.host.unit_calls == [["systemctl", "restart", "imsd.service"]]
    assert h.toasts == ["Call service restarted"]
    assert h.group.get_sensitive()


def test_calls_dismissed_password_is_silent_and_failure_is_not():
    h = Harness(CallsGroup, calls)
    h.host.unit_error = (1, "", "Failed to restart imsd.service: Access denied\n")
    h.group.repair.activate()
    h.wait()
    assert h.toasts == []
    h.host.unit_error = (1, "", "Failed to restart imsd.service: Job failed\n")
    h.group.repair.activate()
    h.wait(2)
    assert h.toasts == ["Could not restart the call service"]


def test_calls_earpiece_switch_and_gain():
    h = Harness(CallsGroup, calls)
    assert h.group.earpiece.get_active() and h.group.gain.get_selected() == 0
    h.group.earpiece.set_active(False)
    h.wait()
    assert h.host.unit_calls[-1][2:4] == ["disable", "--now"]
    assert not h.group.earpiece.get_active()
    h.group.gain.set_selected(9)
    h.wait(2)
    assert h.host.root_calls == [[calls.GAIN_TOOL, "10"]]
    assert h.group.gain.get_selected() == 9 and h.toasts == []


def test_calls_failed_gain_goes_back():
    h = Harness(CallsGroup, calls)
    h.host.root_code = 1
    h.group.gain.set_selected(4)
    h.wait()
    assert h.group.gain.get_selected() == 0
    assert h.toasts == ["Could not change the microphone gain"]
    assert len(h.host.root_calls) == 1


def test_calls_without_units_and_tool():
    host = DemoHost()
    host.units = {}
    host.tools = set()
    h = Harness(CallsGroup, calls, host)
    assert not h.group.repair.get_sensitive()
    assert not h.group.earpiece.get_sensitive()
    assert not h.group.gain.get_sensitive()
    for row in (h.group.repair, h.group.earpiece, h.group.gain):
        assert row.get_subtitle().endswith("is not available on this system")
        assert "imsd" not in row.get_subtitle()
        assert "fp6-" not in row.get_subtitle()


def test_backup_shows_status_and_starts_once():
    h = Harness(BackupGroup, backup)
    assert h.group.last.get_subtitle() == when(h.host.last_backup)
    assert h.group.status.get_subtitle() == "Runs daily"
    h.group.now.activate()
    h.wait()
    assert h.toasts == ["Backup started"]
    assert h.group.status.get_subtitle() == "Running…"
    # Not a second time while it runs.
    assert not h.group.now.get_sensitive()
    assert when(None) == "Never"


def test_android_switches():
    h = Harness(AndroidGroup, android)
    assert not h.group.running.get_active() and not h.group.autostart.get_active()
    h.group.running.set_active(True)
    h.wait()
    assert h.group.running.get_active() and not h.group.autostart.get_active()
    h.group.autostart.set_active(True)
    h.wait(2)
    assert [call[1] for call in h.host.unit_calls] == ["start", "enable"]
    assert h.group.autostart.get_active()


def test_android_refused_change_goes_back():
    h = Harness(AndroidGroup, android)
    h.host.unit_error = (1, "", "Failed to start waydroid-container.service: Access denied\n")
    h.group.running.set_active(True)
    h.wait()
    assert not h.group.running.get_active() and h.toasts == []
    assert len(h.host.unit_calls) == 1


def test_apps_updates_switch_and_portal_restart():
    h = Harness(AppsGroup, apps)
    h.group.updates.set_active(False)
    h.wait()
    assert not h.group.updates.get_active()
    h.group.portal.activate()
    h.wait(2)
    assert h.toasts == ["Document portal restarted"]
    assert h.host.unit_calls[-1] == [
        "systemctl",
        "--user",
        "restart",
        "xdg-document-portal.service",
    ]
