"""The "Android" group: the Waydroid container, now and at boot."""

from fp6_settings import android
from fp6_settings.group import SettingGroup, switch_row

_FAILURE = "Could not change the Android container"


class AndroidGroup(SettingGroup):
    def __init__(self, host, toast, changed):
        super().__init__(
            host,
            toast,
            changed,
            title="Android",
            description="The Waydroid container that Android apps run in. "
            "A running Android needs about 1 GB of memory.",
        )
        self.running = switch_row(
            "Container Running",
            "",
            lambda on: self.start(android.set_running, on, failure=_FAILURE),
        )
        self.add(self.running)
        self.autostart = switch_row(
            "Start at Boot",
            "",
            lambda on: self.start(android.set_autostart, on, failure=_FAILURE),
        )
        self.add(self.autostart)

    def update(self, state):
        container = state.container
        self.running.set_active(container.active)
        self.running.set_sensitive(container.loaded)
        self.running.set_subtitle(
            "" if container.loaded else "Android apps are not available on this system"
        )
        self.autostart.set_active(container.enabled)
        self.autostart.set_sensitive(container.loaded)
