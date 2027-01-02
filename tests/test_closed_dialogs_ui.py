"""Closed dialogs are freed (issue #26): each kind is opened in the app's
window with demo data and closed as the user does; afterwards nothing may
hold it. What this does not show: the memory of a phone. Needs a display."""

import contextlib
import gc
import weakref

import pytest
from gi.repository import Adw, Gio, Gtk
from phosh_toolkit.testing import run_until

from fp6_settings import push
from fp6_settings.demo import DemoHost
from fp6_settings.main import Application

TIMES = 3


@pytest.fixture(scope="module")
def app(display):
    app = Application(DemoHost())
    # Not the instance the user may have open on the same bus.
    app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)
    app.register()
    return app


@pytest.fixture
def window(app):
    app.host = DemoHost()
    app.activate()
    window = app.get_active_window()
    run_until(lambda: window.get_mapped() and settled(window))
    yield window
    window.destroy()


def settled(window):
    """No change runs and the window shows the state after it."""
    busy = window.push.busy or window.wifi.busy or window.grants.busy
    return window.loaded and not (busy or window._loading)


def server(window):
    window.push.server.activate()


def trust(window):
    window.wifi.add_row.activate()


def remove_access(window):
    next(iter(window.grants.remove_buttons.values())).emit("clicked")


def preferences(window):
    window.get_application().activate_action("preferences")


def about(window):
    window.get_application().activate_action("about")


def report(window):
    window.get_application().activate_action("report-problem")


def button(widget, label):
    """The button `label` in `widget`, or None."""
    if isinstance(widget, Gtk.Button) and widget.get_label() == label:
        return widget
    child = widget.get_first_child()
    while child is not None:
        found = button(child, label)
        if found is not None:
            return found
        child = child.get_next_sibling()
    return None


def cancel(dialog):
    dialog.close()


def change_server(dialog):
    dialog.entry.set_text(push.PRESETS[1][0])
    button(dialog, "Change").emit("clicked")


def enter_server(dialog):
    dialog.entry.set_text(push.PRESETS[1][0])
    dialog.entry.emit("entry-activated")


def confirm_removal(dialog):
    button(dialog, "Remove").emit("clicked")


def choose_network(dialog):
    next(iter(dialog.rows.values())).activate()


def opened(window, open_dialog):
    """The dialog `open_dialog` shows, once it is on the screen."""
    open_dialog(window)
    run_until(lambda: window.get_visible_dialog() is not None)
    dialog = window.get_visible_dialog()
    run_until(dialog.get_mapped)
    return dialog


def close(window, dialog, action):
    """Run `action` on `dialog`. libadwaita 1.5 forgets a close() while
    the dialog still opens, so it is repeated."""
    action(dialog)

    def gone():
        if window.get_visible_dialog() is dialog:
            dialog.close()
            return False
        return dialog.get_parent() is None

    run_until(gone)


def left(refs):
    """The objects of `refs` that are still alive after a while."""

    def none():
        gc.collect()
        return not any(ref() is not None for ref in refs)

    with contextlib.suppress(TimeoutError):
        run_until(none, 3)
    return [type(ref()).__name__ for ref in refs if ref() is not None]


@pytest.mark.parametrize(
    ("open_dialog", "action"),
    [
        (server, cancel),
        (server, change_server),
        (server, enter_server),
        (trust, cancel),
        (trust, choose_network),
        (remove_access, cancel),
        (remove_access, confirm_removal),
        (preferences, cancel),
        (about, cancel),
        (report, cancel),
    ],
)
def test_closed_dialog_is_freed(window, open_dialog, action):
    refs = []
    for _ in range(TIMES):
        dialog = opened(window, open_dialog)
        assert isinstance(dialog, Adw.Dialog)
        refs.append(weakref.ref(dialog))
        close(window, dialog, action)
        del dialog
        # A change ends and the window reads the state again.
        run_until(lambda: settled(window))
    assert left(refs) == []


@pytest.mark.parametrize("action", [change_server, enter_server])
def test_the_address_arrives_although_the_dialog_is_emptied(window, action):
    close(window, opened(window, server), action)
    run_until(lambda: window.push.server.get_subtitle() == push.PRESETS[1][0])
    assert window.push.dialog is None
