"""What every setting's group shares: show a state, run a change in a
worker, report a failure and ask the window to reload. A setting may
also have an untitled group of values below its own, repair rows for the
page's Troubleshooting group and a problem for the window's banner."""

from dataclasses import dataclass

from gi.repository import Adw, Gtk
from phosh_toolkit import tasks


@dataclass(frozen=True)
class Problem:
    """A persistent problem for the window's banner, with at most one
    button: `button` is its label, `action()` runs when it is pressed."""

    title: str
    button: str = ""
    action: object = None


class SettingGroup(Adw.PreferencesGroup):
    def __init__(self, host, toast, changed, **properties):
        """`toast(text)` shows a message, `toast(text, undo)` one with an
        Undo button that calls undo(); `changed()` runs after a change so
        the window reloads every group."""
        super().__init__(**properties)
        self.host = host
        self._toast = toast
        self._changed = changed
        # True while update() sets widgets: their signals are not
        # changes by the user.
        self.showing = False
        # True from a change by the user until its command ended: the
        # group stays as it is, also when the window reloads meanwhile
        # (the password dialog makes the window inactive and active).
        self.busy = False
        # Groups the window adds right after this one (values, P2).
        self.parts = [self]
        # Rows the window puts into the Troubleshooting group (P5).
        self.repairs = []
        # Widgets outside `parts` that are insensitive during a change;
        # the window adds the Troubleshooting group if there are repairs.
        self.others = []
        # A Problem shown in the window's banner, or None; set by update().
        self.problem = None
        # The open dialog of this group, or None.
        self.dialog = None

    def open_dialog(self, dialog):
        """Show `dialog` over the window and hold it only while it is
        open, so that it can be freed (window.py, Closer)."""

        def closed(dialog):
            if self.dialog is dialog:
                self.dialog = None

        self.dialog = dialog
        dialog.connect("closed", closed)
        dialog.present(self.get_root())

    def values(self):
        """A new untitled group for read-only values below this one."""
        group = Adw.PreferencesGroup()
        self.parts.append(group)
        return group

    def update(self, state):
        """Set the rows from `state`; for subclasses."""
        raise NotImplementedError

    def show(self, state):
        if self.busy:
            return
        self.showing = True
        try:
            self.update(state)
        finally:
            self.showing = False

    def start(self, change, *args, failure, success=None, undo=None):
        """Run change(host, *args) unless update() caused the signal.
        Afterwards: `failure` as a toast unless the password dialog was
        dismissed (a function of the result and the exception gives a
        text for each failure), `success` as a toast if given (with an
        Undo button calling undo() if that is given), and a reload, also
        after a failure, so the rows show the real state again."""
        if self.showing or self.busy:
            return
        self.busy = True
        for widget in self.parts + self.others:
            widget.set_sensitive(False)

        def done(result, error):
            self.busy = False
            for widget in self.parts + self.others:
                widget.set_sensitive(True)
            if error is not None or not (result.ok or result.dismissed):
                self._toast(failure(result, error) if callable(failure) else failure)
            elif result.ok and success and undo:
                self._toast(success, undo)
            elif result.ok and success:
                self._toast(success)
            self._changed()

        tasks.run(change, done, self.host, *args)


def switch_row(title, subtitle, handler):
    """An AdwSwitchRow calling handler(active) when it is switched."""
    row = Adw.SwitchRow(title=title, subtitle=subtitle)
    row.connect("notify::active", lambda r, _: handler(r.get_active()))
    return row


def button_row(title, subtitle, icon, handler):
    """A row that runs handler() when it is activated."""
    row = Adw.ActionRow(title=title, subtitle=subtitle, activatable=True)
    row.add_prefix(Gtk.Image(icon_name=icon))
    row.connect("activated", lambda _: handler())
    return row
