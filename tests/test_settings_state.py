"""State and changes of the settings that are systemd units and files."""

from fp6_settings import android, apps, backup, calls
from fp6_settings.demo import DemoHost


def test_calls_parse_gain():
    assert calls.parse_gain("# comment\nOTHER=5\nGAIN=3\n") == 3
    assert calls.parse_gain("GAIN=10") == 10
    for text in (None, "", "GAIN=", "GAIN=0", "GAIN=11", "GAIN=loud", "XGAIN=2"):
        assert calls.parse_gain(text) == calls.DEFAULT_GAIN


def test_calls_load_and_changes():
    host = DemoHost()
    state = calls.load(host)
    assert state.imsd.active and state.earpiece.active
    assert state.gain_available and state.gain == 1
    assert calls.repair_volte(host).ok
    assert calls.set_earpiece(host, False).ok
    assert calls.set_gain(host, 4).ok
    assert host.unit_calls == [
        ["systemctl", "restart", "imsd.service"],
        ["systemctl", "--user", "disable", "--now", "earpiece-router.service"],
    ]
    assert host.root_calls == [[calls.GAIN_TOOL, "4"]]
    state = calls.load(host)
    assert not state.earpiece.active and state.gain == 4


def test_backup_status_lines():
    host = DemoHost()
    state = backup.load(host)
    assert state.last_success == host.last_backup
    assert state.status == "Runs daily"
    assert backup.start(host).ok
    assert host.unit_calls == [["systemctl", "start", "--no-block", "fp6-backup.service"]]
    assert backup.load(host).status == "Running…"
    host.units[(backup.SERVICE, False)][0] = "failed"
    assert backup.load(host).status == "The last run failed"
    host.units[(backup.SERVICE, False)][0] = "inactive"
    host.units[(backup.TIMER, False)][0] = "inactive"
    assert backup.load(host).status == "The daily backup is switched off"


def test_android_running_and_autostart_are_separate():
    host = DemoHost()
    assert not android.load(host).container.active
    android.set_running(host, True)
    container = android.load(host).container
    assert container.active and not container.enabled
    android.set_autostart(host, True)
    android.set_running(host, False)
    container = android.load(host).container
    assert not container.active and container.enabled
    assert [call[1] for call in host.unit_calls] == ["start", "enable", "stop"]


def test_apps_updates_and_portal():
    host = DemoHost()
    assert apps.load(host).updates.active
    apps.set_updates(host, False)
    apps.restart_portal(host)
    assert host.unit_calls == [
        ["systemctl", "--user", "disable", "--now", "nexumia-apps-update.timer"],
        ["systemctl", "--user", "restart", "xdg-document-portal.service"],
    ]
    state = apps.load(host)
    assert not state.updates.active and state.portal.active


def test_missing_units_and_tool():
    host = DemoHost()
    host.units = {}
    host.tools = set()
    assert not calls.load(host).imsd.loaded and not calls.load(host).gain_available
    assert not backup.load(host).service.loaded
    assert not android.load(host).container.loaded
    assert not apps.load(host).updates.loaded
