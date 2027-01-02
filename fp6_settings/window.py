"""The main window: one scrolling page with a group per setting and, at
the end, a Troubleshooting group with the settings' repair rows; above
it a banner for the first problem a setting reports. The state is read
in a worker (the commands take a moment) when the window opens, when it
becomes the active window again and after every change."""

from dataclasses import dataclass

from gi.repository import Adw, Gio, Gtk
from phosh_toolkit import closing, tasks

from fp6_settings import (
    NAME,
    android,
    apps,
    backup,
    calls,
    grants,
    location,
    privacy,
    push,
    sim,
    wifi,
)
from fp6_settings.android_group import AndroidGroup
from fp6_settings.apps_group import AppsGroup
from fp6_settings.backup_group import BackupGroup
from fp6_settings.calls_group import CallsGroup
from fp6_settings.grants_group import GrantsGroup
from fp6_settings.location_group import LocationGroup
from fp6_settings.privacy_group import PrivacyGroup
from fp6_settings.push_group import PushGroup
from fp6_settings.sim_group import SimGroup
from fp6_settings.wifi_group import WifiGroup

# Attribute of the window and of State, the setting's module and its
# group, in the order of the page.
SETTINGS = (
    ("wifi", wifi, WifiGroup),
    ("privacy", privacy, PrivacyGroup),
    ("location", location, LocationGroup),
    ("grants", grants, GrantsGroup),
    ("sim", sim, SimGroup),
    ("calls", calls, CallsGroup),
    ("push", push, PushGroup),
    ("backup", backup, BackupGroup),
    ("android", android, AndroidGroup),
    ("apps", apps, AppsGroup),
)


@dataclass
class State:
    wifi: wifi.State
    privacy: privacy.State
    location: location.State
    grants: grants.State
    sim: sim.State
    calls: calls.State
    push: push.State
    backup: backup.State
    android: android.State
    apps: apps.State


def load(host):
    return State(**{name: module.load(host) for name, module, _ in SETTINGS})


class Window(Adw.ApplicationWindow):
    def __init__(self, app, host):
        super().__init__(application=app, title=NAME, default_width=360, default_height=720)
        self.set_size_request(360, 294)
        self._host = host
        self._loading = False
        # A reload was asked for while one was running: its result may
        # be older than the change, so read once more.
        self._again = False
        # Reloads finished so far; tests wait for it.
        self.loaded = 0

        menu = Gio.Menu()
        menu.append("Preferences", "app.preferences")
        menu.append("Report a Problem…", "app.report-problem")
        menu.append(f"About {NAME}", "app.about")
        header = Adw.HeaderBar()
        header.pack_end(
            Gtk.MenuButton(
                icon_name="open-menu-symbolic", menu_model=menu, tooltip_text="Main Menu"
            )
        )

        self._toasts = Adw.ToastOverlay()
        page = Adw.PreferencesPage()
        self.troubleshooting = Adw.PreferencesGroup(
            title="Troubleshooting",
            description="Repairs for when something stopped working",
        )
        for name, _, group_class in SETTINGS:
            group = group_class(host, self.toast, self.reload)
            setattr(self, name, group)
            for part in group.parts:
                page.add(part)
            for row in group.repairs:
                self.troubleshooting.add(row)
            if group.repairs:
                group.others.append(self.troubleshooting)
        page.add(self.troubleshooting)
        self._toasts.set_child(page)

        self.banner = Adw.Banner()
        self._problem = None
        self.banner.connect("button-clicked", lambda _: self._problem and self._problem.action())

        view = Adw.ToolbarView(content=self._toasts)
        view.add_top_bar(header)
        view.add_top_bar(self.banner)
        self.set_content(view)
        # Closed dialogs are freed (phosh-toolkit docs/closed-pages.md).
        closing.Closer("fp6_settings").follow(self)

        # Back from the Wi-Fi settings or another app: the network or
        # the SIM may have changed.
        self.connect("notify::is-active", lambda *_: self.is_active() and self.reload())
        self.reload()

    def toast(self, text, undo=None):
        toast = Adw.Toast(title=text, use_markup=False)
        if undo is not None:
            toast.set_button_label("Undo")
            toast.connect("button-clicked", lambda _: undo())
        self._toasts.add_toast(toast)

    def _show_problem(self):
        """The first problem in page order in the banner, or none."""
        groups = [getattr(self, name) for name, _, _ in SETTINGS]
        self._problem = next((g.problem for g in groups if g.problem), None)
        if self._problem is None:
            self.banner.set_revealed(False)
            return
        self.banner.set_title(self._problem.title)
        self.banner.set_button_label(self._problem.button or None)
        self.banner.set_revealed(True)

    def reload(self):
        if self._loading:
            self._again = True
            return
        self._loading = True
        tasks.run(load, self._on_loaded, self._host)

    def _on_loaded(self, state, error):
        self._loading = False
        if error is None:
            for name, _, _ in SETTINGS:
                getattr(self, name).show(getattr(state, name))
            self._show_problem()
        else:
            self.toast("Could not read the settings")
        self.loaded += 1
        if self._again:
            self._again = False
            self.reload()
