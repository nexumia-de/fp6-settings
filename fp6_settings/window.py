"""The main window: one scrolling page with a group per setting. The state is read
in a worker (the commands take a moment) when the window opens, when it
becomes the active window again and after every change."""

from dataclasses import dataclass

from gi.repository import Adw, Gio, Gtk
from phosh_toolkit import tasks

from fp6_settings import NAME, android, apps, backup, calls, push, sim, wifi
from fp6_settings.android_group import AndroidGroup
from fp6_settings.apps_group import AppsGroup
from fp6_settings.backup_group import BackupGroup
from fp6_settings.calls_group import CallsGroup
from fp6_settings.push_group import PushGroup
from fp6_settings.sim_group import SimGroup
from fp6_settings.wifi_group import WifiGroup

# Attribute of the window and of State, the setting's module and its
# group, in the order of the page.
SETTINGS = (
    ("wifi", wifi, WifiGroup),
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
        for name, _, group_class in SETTINGS:
            group = group_class(host, self.toast, self.reload)
            setattr(self, name, group)
            page.add(group)
        self._toasts.set_child(page)

        view = Adw.ToolbarView(content=self._toasts)
        view.add_top_bar(header)
        self.set_content(view)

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
        else:
            self.toast("Could not read the settings")
        self.loaded += 1
        if self._again:
            self._again = False
            self.reload()
