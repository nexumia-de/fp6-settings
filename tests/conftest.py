import os

import gi
import pytest

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk  # noqa: E402

# The preferences of a test never touch the user's.
os.environ.setdefault("XDG_CONFIG_HOME", "/nonexistent/fp6-settings-tests")


@pytest.fixture(scope="session")
def display():
    """Tests of widgets need a display (CI: xvfb); skipped without one."""
    if not Gtk.init_check():
        pytest.skip("no display")
    Adw.init()
