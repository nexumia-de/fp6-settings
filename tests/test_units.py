from fp6_settings import units
from fp6_settings.demo import DemoHost
from fp6_settings.host import Result

SHOW = "LoadState=loaded\nActiveState={}\nUnitFileState={}\n"


def test_parse_show():
    unit = units.parse_show(SHOW.format("active", "enabled"))
    assert unit == units.Unit(loaded=True, active=True, enabled=True)
    assert units.parse_show(SHOW.format("activating", "static")).activating
    failed = units.parse_show(SHOW.format("failed", "static"))
    assert failed.failed and not failed.active and not failed.enabled
    assert (
        units.parse_show("LoadState=not-found\nActiveState=inactive\nUnitFileState=\n")
        == units.Unit()
    )
    assert units.parse_show("") == units.Unit()


def test_query_and_changes_use_the_user_manager_for_user_units():
    host = DemoHost()
    assert units.query(host, "earpiece-router.service", user=True).active
    # The same name does not exist as a system unit.
    assert not units.query(host, "earpiece-router.service").loaded
    assert units.set_enabled(host, "earpiece-router.service", False, user=True).ok
    assert host.unit_calls == [
        ["systemctl", "--user", "disable", "--now", "earpiece-router.service"]
    ]
    unit = units.query(host, "earpiece-router.service", user=True)
    assert not unit.active and not unit.enabled


def test_dismissed_password_dialog_is_not_a_failure():
    refused = Result(1, "", "Failed to restart imsd.service: Access denied\n")
    assert refused.dismissed and not refused.ok
    assert Result(126, "", "").dismissed
    assert not Result(1, "", "Failed to restart imsd.service: Unit not found\n").dismissed
    assert not Result(0, "", "").dismissed
