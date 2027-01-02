"""Commands and files of the phone. Every setting reads and changes the
system only through a Host, so tests and screenshots can put a recorded
phone in its place (fp6_settings/demo.py). No GTK."""

import http.client
import os
import subprocess
import urllib.error
import urllib.request
from typing import NamedTuple

# pkexec: the authentication dialog was dismissed.
DISMISSED = 126
# The shell's "command not found", also used when the program is missing.
NOT_FOUND = 127
TIMED_OUT = 124
# Host.http_get: the server answered with an HTTP error.
HTTP_ERROR = 2


class Result(NamedTuple):
    code: int
    out: str
    err: str

    @property
    def ok(self):
        return self.code == 0

    @property
    def dismissed(self):
        """The user closed the password dialog: pkexec's own status, or
        systemd's answer when polkit refused a unit change."""
        return self.code == DISMISSED or (self.code != 0 and "Access denied" in self.err)


class Host:
    @property
    def home(self):
        """The user's home directory."""
        return os.path.expanduser("~")

    def run(self, argv, timeout=20):
        """Run argv as the user; never raises for a failing command."""
        # Parsed output must not depend on the user's language.
        env = dict(os.environ, LC_ALL="C")
        try:
            # A file name need not be text: its odd bytes are replaced.
            done = subprocess.run(
                argv,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
                env=env,
                check=False,
            )
        except FileNotFoundError:
            return Result(NOT_FOUND, "", f"{argv[0]}: not found")
        except subprocess.TimeoutExpired:
            return Result(TIMED_OUT, "", f"{argv[0]}: no answer after {timeout} s")
        return Result(done.returncode, done.stdout, done.stderr)

    def run_as_root(self, argv, timeout=180):
        """Run argv as root through polkit, which asks for the password.
        argv[0] is an absolute path: pkexec and the policy in
        data/de.nexumia.Fp6Settings.policy match on it."""
        return self.run(["pkexec", *argv], timeout=timeout)

    def read(self, path):
        """Text of a file, or None if it cannot be read."""
        try:
            with open(path, encoding="utf-8") as f:
                return f.read()
        except OSError:
            return None

    def mtime(self, path):
        """Seconds since the epoch of the file's last change, or None."""
        try:
            return os.stat(path).st_mtime
        except OSError:
            return None

    def executable(self, path):
        return os.access(path, os.X_OK)

    def http_get(self, url, timeout=10):
        """Result 0 and the body for an HTTP 2xx answer, HTTP_ERROR for
        another answer, else 1 (no answer); err is the reason. Sends no
        cookies or identity of the user."""
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "fp6-settings"})
            with urllib.request.urlopen(request, timeout=timeout) as answer:
                return Result(0, answer.read(65536).decode("utf-8", "replace"), "")
        except urllib.error.HTTPError as error:
            return Result(HTTP_ERROR, "", str(error))
        except (OSError, ValueError, http.client.HTTPException) as error:
            return Result(1, "", str(error))

    def app_name(self, app_id):
        """Name of the app with this id from its desktop file, or None."""
        import gi

        try:
            # GLib 2.86 moved it; Gio's copy is deprecated there.
            gi.require_version("GioUnix", "2.0")
            from gi.repository import GioUnix as Gio
        except (ImportError, ValueError):
            from gi.repository import Gio
        try:
            info = Gio.DesktopAppInfo.new(f"{app_id}.desktop")
        except TypeError:  # PyGObject: the constructor returned NULL
            return None
        return info.get_name() if info else None
