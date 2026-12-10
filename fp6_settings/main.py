import os
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, Gtk  # noqa: E402
from phosh_toolkit import feedback, release_notes, style  # noqa: E402

from fp6_settings import APP_ID, DEMO_ENV, NAME, REPO, REPO_URL, SUPPORT_URL, VERSION  # noqa: E402
from fp6_settings import preferences as prefs  # noqa: E402
from fp6_settings.demo import DemoHost  # noqa: E402
from fp6_settings.host import Host  # noqa: E402
from fp6_settings.window import Window  # noqa: E402

_SOURCE = Path(__file__).resolve().parent.parent
# Running from the source tree: the metainfo is not installed.
_METAINFO = _SOURCE / "data" / "de.nexumia.Fp6Settings.metainfo.xml"


class Application(Adw.Application):
    def __init__(self, host=None):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        if host is None:
            host = DemoHost() if os.environ.get(DEMO_ENV) else Host()
        self.host = host
        self._store = prefs.store()
        self._preferences = self._store.load()
        for name, handler in (
            ("about", self._on_about),
            ("preferences", self._on_preferences),
            ("quit", lambda *_: self.quit()),
        ):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", handler)
            self.add_action(action)
        # app.report-problem (phosh-toolkit docs/feedback.md).
        feedback.install(self, repo=REPO, app_name=NAME, version=VERSION)
        self.set_accels_for_action("app.quit", ["<Control>q"])
        self.set_accels_for_action("app.preferences", ["<Control>comma"])

    def do_startup(self):
        Adw.Application.do_startup(self)
        css = Gtk.CssProvider()
        css.load_from_path(str(Path(__file__).with_name("style.css")))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        style.apply(self._preferences.style)
        # Running from the source tree: the icon is not installed.
        icons = _SOURCE / "data" / "icons"
        if icons.is_dir():
            Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(str(icons))

    def do_activate(self):
        window = self.get_active_window() or Window(self, self.host)
        window.present()

    def _on_preferences(self, *_):
        prefs.PreferencesDialog(self._preferences, self._store.save).present(
            self.get_active_window()
        )

    def _on_about(self, *_):
        dialog = Adw.AboutDialog(
            application_name=NAME,
            application_icon=APP_ID,
            version=VERSION,
            developer_name="suitably",
            website=REPO_URL,
            issue_url=feedback.issue_url(REPO, VERSION),
            license_type=Gtk.License.AGPL_3_0,
            comments="Settings of a Fairphone 6 that the stock settings apps do not offer.",
        )
        release_notes.add_to(dialog, APP_ID, _METAINFO)
        dialog.add_link("Support Development", SUPPORT_URL)
        dialog.present(self.get_active_window())


def main(argv):
    return Application().run(argv)
