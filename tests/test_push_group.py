"""The "Push" group with DemoHost."""

import pytest
from test_unit_groups import Harness

from fp6_settings import push
from fp6_settings.demo import DemoHost
from fp6_settings.push_group import PushGroup
from fp6_settings.push_server_dialog import ServerDialog

pytestmark = pytest.mark.usefixtures("display")


def test_shows_state_server_and_apps_without_running_a_change():
    h = Harness(PushGroup, push)
    g = h.group
    assert g.problem is None
    assert g.server.get_subtitle() == "https://unifiedpush.kde.org"
    assert g.server.get_sensitive()
    assert g.apps.get_subtitle() == "2 apps"
    assert [(r.get_title(), r.get_subtitle()) for r in g.app_rows] == [
        ("Chat", "Matrix: @alex:example.org"),
        ("org.example.Mail", ""),
    ]
    assert h.host.unit_calls == [] and h.host.push_calls == []


def test_change_server_and_failures_as_toasts():
    h = Harness(PushGroup, push)
    h.group.change_server("https://ntfy.sh")
    h.wait()
    assert h.toasts == ["Push server changed"]
    assert h.group.server.get_subtitle() == "https://ntfy.sh"
    h.group.change_server("https://down.example.org")
    h.wait(2)
    assert h.toasts[-1] == "The server cannot be reached"
    assert len(h.host.push_calls) == 1


def test_failed_call_shows_a_sentence_and_logs_the_error(caplog):
    h = Harness(PushGroup, push)
    # Stops after the state was read: busctl fails with its own text.
    h.host.units[(push.SERVICE, True)][0] = "inactive"
    h.group.change_server("https://ntfy.sh")
    h.wait()
    assert h.toasts == ["Could not change the push server"]
    assert "not activatable" in caplog.text


def test_server_row_opens_a_dialog_and_looks_like_it():
    g = Harness(PushGroup, push).group
    assert g.server.get_title() == "Push Server"
    assert not g.server.has_css_class("property")
    assert isinstance(g.open_server_dialog(), ServerDialog)


def test_stopped_and_missing_distributor():
    host = DemoHost()
    host.units[(push.SERVICE, True)][0] = "inactive"
    h = Harness(PushGroup, push, host)
    assert h.group.problem.title == "The push service is not running"
    assert h.group.problem.button == "Restart"
    assert not h.group.server.get_sensitive() and h.group.open_server_dialog() is None
    assert h.group.restart.get_sensitive()
    # The banner's button.
    h.group.problem.action()
    h.wait()
    assert h.toasts == ["Push service restarted"]
    assert h.group.problem is None
    host = DemoHost()
    del host.units[(push.SERVICE, True)]
    h = Harness(PushGroup, push, host)
    assert h.group.server.get_subtitle() == (
        "Instant notifications are not available on this system"
    )
    assert not h.group.server.get_sensitive()
    assert not h.group.apps_group.get_visible() and not h.group.restart.get_visible()
    assert h.group.problem is None


@pytest.mark.parametrize(
    ("status", "title", "button"),
    [
        (push.NO_NETWORK, "Push notifications are not connected", ""),
        (push.AUTHENTICATION_ERROR, "The push server refused the login", "Change Server"),
        (push.NO_SETUP, "No push server is set up", "Change Server"),
    ],
)
def test_problems_of_the_running_service_go_to_the_banner(status, title, button):
    host = DemoHost()
    host.push_status = status
    g = Harness(PushGroup, push, host).group
    assert (g.problem.title, g.problem.button) == (title, button)
    if button:
        assert isinstance(g.problem.action(), ServerDialog)


def test_healthy_states_show_no_problem():
    for status in (push.UNKNOWN, push.IDLE, push.CONNECTED):
        host = DemoHost()
        host.push_status = status
        assert Harness(PushGroup, push, host).group.problem is None


def test_other_provider_is_shown_not_changed():
    host = DemoHost()
    host.push_provider = "Gotify"
    h = Harness(PushGroup, push, host)
    assert h.group.server.get_subtitle() == "Gotify: https://unifiedpush.kde.org"
    assert not h.group.server.get_sensitive()


def test_dialog_presets_and_validation():
    changed = []
    dialog = ServerDialog("https://unifiedpush.kde.org", changed.append)
    assert dialog.get_response_enabled("change")
    dialog.entry.set_text("not a url at all")
    assert not dialog.get_response_enabled("change")
    dialog.entry.set_text("")
    assert not dialog.get_response_enabled("change")
    preset = dialog.get_extra_child().get_row_at_index(2)
    preset.activate()
    assert dialog.entry.get_text() == "https://ntfy.sh"
    dialog.emit("response", "change")
    assert changed == ["https://ntfy.sh"]
    dialog.emit("response", "cancel")
    assert changed == ["https://ntfy.sh"]
