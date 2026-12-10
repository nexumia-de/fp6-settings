"""The app's own preferences: light or dark, kept in
$XDG_CONFIG_HOME/fp6-settings/settings.json."""

from dataclasses import dataclass

from gi.repository import Adw
from phosh_toolkit import settings
from phosh_toolkit.style import style_row


@dataclass
class Preferences:
    style: str = "system"


def store():
    return settings.JsonStore(
        settings.app_dir("config", "fp6-settings") / "settings.json", Preferences
    )


class PreferencesDialog(Adw.PreferencesDialog):
    def __init__(self, preferences, save):
        """`save(preferences)` keeps a changed choice."""
        super().__init__(search_enabled=False)

        def on_style(style):
            preferences.style = style
            save(preferences)

        group = Adw.PreferencesGroup(title="Appearance")
        group.add(style_row(preferences.style, on_style))
        page = Adw.PreferencesPage()
        page.add(group)
        self.add(page)
