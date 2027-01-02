"""The File Access group."""

import pytest
from gi.repository import Gtk
from phosh_toolkit.testing import run_until

from fp6_settings import grants, grants_group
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

    def ask_to_remove(self, grant_id):
        """Press the bin; the dialog that then asks."""
        self.group.remove_buttons[grant_id].emit("clicked")
        return self.group.dialog

    def answer(self, label):
        """Press the dialog's button `label`; for an answer that changes
        something, wait until the change has begun. Not until the dialog
        is gone: without a window it closes on some systems only later
        (that it is let go of is tests/test_closed_dialogs_ui.py's)."""
        before = self.changes
        button(self.group.dialog, label).emit("clicked")
        if label != "Cancel":
            run_until(lambda: not self.group.get_sensitive() or self.changes > before)


def button(widget, label):
    if isinstance(widget, Gtk.Button) and widget.get_label() == label:
        return widget
    child = widget.get_first_child()
    while child is not None:
        found = button(child, label)
        if found is not None:
            return found
        child = child.get_next_sibling()
    return None


def titles(h):
    return [(row.get_title(), row.get_subtitle()) for row in h.group.rows]


def test_lists_the_grants_below_the_switch_and_runs_nothing():
    h = Harness()
    assert titles(h) == [
        ("Holiday.jpg", "Chat · ~/Pictures"),
        # Open to two apps, one of them running: one row.
        ("Maps", "Maps, Chat · ~ · In use"),
        ("Old Letter.pdf", "No app · ~/Documents"),
    ]
    assert sorted(h.group.keep_buttons) == ["aaaa1111", "bbbb2222", "cccc3333"]
    assert [h.group.keep_buttons[i].get_active() for i in ("aaaa1111", "bbbb2222")] == [
        False,
        True,
    ]
    assert h.group.daily.get_sensitive() and not h.group.daily.get_active()
    # The switch in the titled group, the files in their own below (P2),
    # folded until they are asked for.
    assert h.group.parts[0] is h.group and len(h.group.parts) == 2
    assert h.group.files.is_ancestor(h.group.parts[1])
    assert h.group.files.get_subtitle() == "3 open to apps"
    assert h.group.files.get_sensitive() and not h.group.files.get_expanded()
    assert h.host.user_calls == [] and h.host.unit_calls == [] and not h.group.busy


def test_files_with_the_same_name_differ_by_their_folder():
    host = DemoHost()
    host.grants = [
        ["aaaa1111", "org.example.Chat", False, False, "/home/demo/Downloads"],
        ["bbbb2222", "org.example.Chat", False, False, "/media/card/Downloads"],
    ]
    assert titles(Harness(host)) == [
        ("Downloads", "Chat · ~"),
        ("Downloads", "Chat · /media/card"),
    ]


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


def test_pin_button_keeps_and_lets_go():
    h = Harness()
    h.group.files.set_expanded(True)
    h.group.keep_buttons["aaaa1111"].set_active(True)
    h.wait()
    assert h.host.user_calls == [[grants.TOOL, "keep", "aaaa1111"]]
    assert h.group.keep_buttons["aaaa1111"].get_active()
    # One press for the row of two apps.
    h.group.keep_buttons["bbbb2222"].set_active(False)
    h.wait(2)
    assert h.host.user_calls[-1] == [grants.TOOL, "unkeep", "bbbb2222"]
    assert len(h.host.user_calls) == 2
    assert not h.group.keep_buttons["bbbb2222"].get_active() and h.toasts == []
    assert not [grant for grant in h.host.grants if grant[0] == "bbbb2222" and grant[2]]
    # The reload leaves the files unfolded.
    assert h.group.files.get_expanded()


def test_remove_button_asks_first():
    h = Harness()
    dialog = h.ask_to_remove("cccc3333")
    assert dialog.get_heading() == "Remove Access?"
    assert dialog.get_body() == "“Old Letter.pdf” is open to no app."
    assert dialog.get_close_response() == dialog.get_default_response() == "cancel"
    h.answer("Cancel")
    assert h.host.user_calls == [] and h.changes == 0 and len(h.group.rows) == 3
    h.ask_to_remove("cccc3333")
    h.answer("Remove")
    assert not h.group.get_sensitive()
    h.wait()
    assert h.host.user_calls == [[grants.TOOL, "remove", "cccc3333"]]
    assert [title for title, _ in titles(h)] == ["Holiday.jpg", "Maps"]
    assert h.group.files.get_subtitle() == "2 open to apps"
    assert h.toasts == [] and h.group.get_sensitive()


def test_the_question_says_what_removing_costs():
    by_id = {grant.id: grant for grant in grants.load(DemoHost()).grants}
    assert grants_group.remove_question(by_id["aaaa1111"]) == (
        "Chat can open “Holiday.jpg” again only after it is picked there once more."
    )
    assert grants_group.remove_question(by_id["bbbb2222"]) == (
        "Maps, Chat can open “Maps” again only after it is picked there once more. "
        "The app is running and may be using it. It will no longer be pinned."
    )


def test_a_failed_change_goes_back_with_a_toast():
    h = Harness()
    # Gone meanwhile, e.g. removed in a terminal.
    h.host.grants = [grant for grant in h.host.grants if grant[0] != "aaaa1111"]
    h.group.keep_buttons["aaaa1111"].set_active(True)
    h.wait()
    assert h.toasts == [grants_group.PIN_FAILED]
    assert "aaaa1111" not in h.group.keep_buttons
    h.host.portal = False
    h.ask_to_remove("bbbb2222")
    h.answer("Remove")
    h.wait(2)
    assert h.toasts[-1] == grants_group.REMOVE_FAILED
    assert titles(h) == []
    assert h.group.files.get_subtitle() == "File access cannot be managed on this system"
    assert not h.group.files.get_sensitive() and not h.group.files.get_expanded()


def test_a_failed_switch_says_so():
    h = Harness()
    del h.host.units[(grants.TIMER, True)]
    # The switch is insensitive without the unit; a unit that vanished
    # after the last reload still gets the command.
    h.group.daily.set_active(True)
    h.wait()
    assert h.toasts == [grants_group.DAILY_FAILED]


def test_without_grants_command_or_timer():
    host = DemoHost()
    host.grants = []
    h = Harness(host)
    assert titles(h) == []
    assert h.group.files.get_subtitle() == "None open to apps"
    assert not h.group.files.get_sensitive()
    host.tools = set()
    host.units = {}
    h.changed()
    assert h.group.files.get_subtitle() == "File access cannot be managed on this system"
    assert not h.group.daily.get_sensitive()
    assert h.group.daily.get_subtitle() == "The daily clean-up is not available on this system"


def test_many_files_stay_folded():
    host = DemoHost()
    host.grants = [
        [f"grant{n}", "org.example.Chat", False, False, f"/home/demo/File {n}"] for n in range(40)
    ]
    h = Harness(host)
    assert len(h.group.rows) == 40 and h.group.files.get_subtitle() == "40 open to apps"
    assert not h.group.files.get_expanded()


def test_toasts_fit_at_360_px():
    # About 35 characters (docs/design.md); the texts the group shows.
    for text in (grants_group.DAILY_FAILED, grants_group.PIN_FAILED, grants_group.REMOVE_FAILED):
        assert len(text) <= 35
