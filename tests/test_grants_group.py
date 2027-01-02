"""The File Access group."""

import pytest
from phosh_toolkit.testing import run_until

from fp6_settings import grants
from fp6_settings.demo import DemoHost
from fp6_settings.grants_group import GrantsGroup

pytestmark = pytest.mark.usefixtures("display")


class Harness:
    """The group with the window's part: toasts are recorded and a
    change reloads the group."""

    def __init__(self, host=None):
        self.host = host or DemoHost()
        self.toasts = []
        self.changes = 0
        self.group = GrantsGroup(self.host, self.toasts.append, self.changed)
        self.group.show(grants.load(self.host))

    def changed(self):
        self.changes += 1
        self.group.show(grants.load(self.host))

    def wait(self, changes=1):
        run_until(lambda: self.changes >= changes)


def titles(h):
    return [(row.get_title(), row.get_subtitle()) for row in h.group.rows]


def test_lists_the_grants_below_the_switch_and_runs_nothing():
    h = Harness()
    assert titles(h) == [
        ("Holiday.jpg", "Chat"),
        ("Maps", "Maps"),
        ("Old Letter.pdf", "No app"),
    ]
    assert [h.group.keep_buttons[i].get_active() for i in ("aaaa1111", "bbbb2222")] == [
        False,
        True,
    ]
    assert h.group.daily.get_sensitive() and not h.group.daily.get_active()
    # The switch in the titled group, the list in its own below (P2).
    assert h.group.parts == [h.group, h.group.list]
    assert h.host.user_calls == [] and h.host.unit_calls == [] and not h.group.busy


def test_switch_enables_and_disables_the_daily_timer():
    h = Harness()
    h.group.daily.set_active(True)
    h.wait()
    assert h.host.unit_calls == [["systemctl", "--user", "enable", "--now", grants.TIMER]]
    assert h.group.daily.get_active()
    h.group.daily.set_active(False)
    h.wait(2)
    assert h.host.unit_calls[-1][2:4] == ["disable", "--now"]
    assert not h.group.daily.get_active() and h.toasts == []


def test_keep_button_keeps_and_lets_go():
    h = Harness()
    h.group.keep_buttons["aaaa1111"].set_active(True)
    h.wait()
    assert h.host.user_calls == [[grants.TOOL, "keep", "aaaa1111"]]
    assert h.group.keep_buttons["aaaa1111"].get_active()
    h.group.keep_buttons["bbbb2222"].set_active(False)
    h.wait(2)
    assert h.host.user_calls[-1] == [grants.TOOL, "unkeep", "bbbb2222"]
    assert not h.group.keep_buttons["bbbb2222"].get_active() and h.toasts == []


def test_remove_button_removes_at_once_and_says_so():
    h = Harness()
    h.group.remove_buttons["cccc3333"].emit("clicked")
    assert not h.group.list.get_sensitive()
    h.wait()
    assert h.host.user_calls == [[grants.TOOL, "remove", "cccc3333"]]
    assert [title for title, _ in titles(h)] == ["Holiday.jpg", "Maps"]
    assert h.toasts == ["Removed; the app can ask again"]
    assert h.group.list.get_sensitive()


def test_a_failed_change_goes_back_with_a_toast():
    h = Harness()
    # Gone meanwhile, e.g. removed in a terminal.
    h.host.grants = [grant for grant in h.host.grants if grant[0] != "aaaa1111"]
    h.group.keep_buttons["aaaa1111"].set_active(True)
    h.wait()
    assert h.toasts == ["Could not change file access"]
    assert "aaaa1111" not in h.group.keep_buttons
    h.host.portal = False
    h.group.remove_buttons["bbbb2222"].emit("clicked")
    h.wait(2)
    assert h.toasts[-1] == "Could not remove file access"
    assert titles(h) == [("Not Available", "File access cannot be managed on this system")]


def test_without_grants_command_or_timer():
    host = DemoHost()
    host.grants = []
    h = Harness(host)
    assert titles(h) == [("No App Has Access to Files", "")]
    host.tools = set()
    host.units = {}
    h.changed()
    assert [title for title, _ in titles(h)] == ["Not Available"]
    assert not h.group.daily.get_sensitive()
    assert h.group.daily.get_subtitle() == "The daily clean-up is not available on this system"


def test_toasts_fit_at_360_px():
    # About 35 characters (docs/design.md).
    for text in (
        "Could not change daily clean-up",
        "Could not change file access",
        "Could not remove file access",
        "Removed; the app can ask again",
    ):
        assert len(text) <= 35
