"""Push: the UnifiedPush distributor KUnifiedPush, through which apps get
push notifications. Its state, the push server and the registered apps
come from its D-Bus management interface (the one its Plasma settings
module uses), or from its config files when it is not running. The
server is changed only through that interface, so the distributor moves
every registered app to the new server and sends it a new endpoint
(docs/settings.md#push). Tokens and endpoints are never read. No GTK."""

import json
import time
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from fp6_settings import push_config, units
from fp6_settings.host import HTTP_ERROR, Result

SERVICE = "kunifiedpush-distributor.service"
BUS = "org.unifiedpush.Distributor.kde"
PATH = "/Management"
INTERFACE = "org.kde.kunifiedpush.Management"

NTFY = "Ntfy"
# Provider ids of KUnifiedPush and their names; only ntfy is offered.
PROVIDERS = {
    NTFY: "ntfy",
    "Gotify": "Gotify",
    "NextPush": "NextPush",
    "Autopush": "Mozilla WebPush",
}
# (URL, title, note) offered when changing the server.
PRESETS = (
    ("https://unifiedpush.kde.org", "KDE", "Free server of the KDE community"),
    ("https://ntfy.sh", "ntfy.sh", "Rate-limited: not for apps of large Matrix servers"),
)

# KUnifiedPush::DistributorStatus.
UNKNOWN, IDLE, CONNECTED, NO_NETWORK, AUTHENTICATION_ERROR, NO_SETUP = range(6)
STATUS = {
    UNKNOWN: "Starting…",
    IDLE: "Ready, no app uses it",
    CONNECTED: "Connected",
    NO_NETWORK: "Not connected",
    AUTHENTICATION_ERROR: "The server refused the login",
    NO_SETUP: "No server set up",
}


@dataclass(frozen=True)
class App:
    # Name of the app's desktop file, else the service name.
    name: str
    # What the app registered for, e.g. the account; may be empty.
    description: str = ""


@dataclass
class State:
    unit: units.Unit = units.Unit()
    # The management interface answered.
    running: bool = False
    # A STATUS key while running, else None.
    status: int | None = None
    error: str = ""
    provider: str = ""
    url: str = ""
    apps: list = field(default_factory=list)

    @property
    def available(self):
        return self.running or self.unit.loaded

    @property
    def provider_name(self):
        return PROVIDERS.get(self.provider, self.provider)


def _busctl(host, method, *args):
    """The answer of a management method as Python data, or None."""
    argv = ["busctl", "--user", "--json=short", "call", BUS, PATH, INTERFACE, method, *args]
    result = host.run(argv, timeout=10)
    if not result.ok:
        return None
    try:
        return json.loads(result.out)["data"][0]
    except (ValueError, KeyError, IndexError, TypeError):
        return None


def _value(variant):
    """The plain value of a busctl JSON variant ({"type", "data"})."""
    return variant.get("data") if isinstance(variant, dict) else variant


def _apps(host, clients):
    return [App(host.app_name(name) or name, description) for name, description in clients]


def load(host):
    state = State(unit=units.query(host, SERVICE, user=True))
    status = _busctl(host, "status")
    if isinstance(status, int):
        state.running = True
        state.status = status if status in STATUS else UNKNOWN
        state.error = _busctl(host, "errorMessage") or ""
        state.provider = _busctl(host, "pushProviderId") or ""
        if state.provider:
            config = _busctl(host, "pushProviderConfiguration", "s", state.provider) or {}
            state.url = str(_value(config.get("Url")) or "")
        clients = _busctl(host, "registeredClients") or []
        # (token, service name, description): the token stays here.
        state.apps = _apps(host, [(c[1], c[2]) for c in clients if len(c) == 3])
        return state
    config = push_config.load(host)
    state.provider, state.url = push_config.provider(config)
    state.apps = _apps(host, push_config.clients(config))
    return state


def normalize(text):
    """The server URL as given to the distributor ("https://" added, no
    trailing slash), or None if it is not an http(s) URL of a server."""
    text = (text or "").strip()
    if text and "://" not in text:
        text = "https://" + text
    try:
        parts = urlsplit(text)
        parts.port  # noqa: B018 -- raises for an invalid port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname or " " in text:
        return None
    if parts.query or parts.fragment or parts.username or parts.password:
        return None
    return f"{parts.scheme}://{parts.netloc}{parts.path}".rstrip("/")


# Why a server change failed, for the user; set_server's other errors
# come from busctl and are not.
NOT_ADDRESS = "Not a server address"
NOT_RUNNING = "The push service is not running"
NOT_NTFY = "This is not an ntfy server"
UNREACHABLE = "The server cannot be reached"
MESSAGES = (NOT_ADDRESS, NOT_RUNNING, NOT_NTFY, UNREACHABLE)


def check_server(host, url):
    """Result 0 if `url` is an ntfy server that is up: its /v1/health
    answers {"healthy": true}."""
    answer = host.http_get(url + "/v1/health", timeout=10)
    if answer.code == HTTP_ERROR:
        return Result(1, "", NOT_NTFY)
    if not answer.ok:
        return Result(1, "", UNREACHABLE)
    try:
        healthy = json.loads(answer.out).get("healthy") is True
    except (ValueError, AttributeError):
        healthy = False
    return Result(0, "", "") if healthy else Result(1, "", NOT_NTFY)


def set_server(host, state, text):
    """Make the ntfy server at `text` the push server. The distributor
    unregisters every app from the old server, registers it with the new
    one and sends it the new endpoint. A login of the old server is not
    sent to the new one (AuthMethod None)."""
    url = normalize(text)
    if url is None:
        return Result(1, "", NOT_ADDRESS)
    if not state.running:
        return Result(1, "", NOT_RUNNING)
    if state.provider == NTFY and normalize(state.url) == url:
        return Result(0, "", "")
    checked = check_server(host, url)
    if not checked.ok:
        return checked
    # setPushProvider sends no reply.
    argv = ["busctl", "--user", "--expect-reply=no", "call", BUS, PATH, INTERFACE]
    config = ["2", "Url", "s", url, "AuthMethod", "s", "None"]
    result = host.run([*argv, "setPushProvider", "sa{sv}", NTFY, *config], timeout=10)
    # No reply: wait a moment for the stored URL, so the reload after
    # the change shows the new server.
    for _ in range(10 if result.ok else 0):
        config = _busctl(host, "pushProviderConfiguration", "s", NTFY)
        if not isinstance(config, dict) or _value(config.get("Url")) == url:
            break
        time.sleep(0.3)
    return result


def restart(host):
    """Restart the distributor; it then connects to the server again."""
    return units.change(host, "restart", SERVICE, user=True)
