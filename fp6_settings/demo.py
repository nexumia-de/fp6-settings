"""A recorded phone for tests and screenshots: answers the commands the
settings run with invented data and keeps changes in memory, so the app
never shows or changes the real phone (docs/architecture.md, demo mode).
No GTK."""

import json

from fp6_settings import android, apps, backup, calls, grants, location, push, sim, wifi
from fp6_settings.host import HTTP_ERROR, NOT_FOUND, Result

HOME = "11111111-1111-4111-8111-111111111111"
OFFICE = "22222222-2222-4222-8222-222222222222"
CAFE = "33333333-3333-4333-8333-333333333333"
LIBRARY = "44444444-4444-4444-8444-444444444444"
# A saved connection that is not Wi-Fi.
VPN = "55555555-5555-4555-8555-555555555555"


class DemoHost:
    def __init__(self):
        self.names = {
            HOME: "Home",
            OFFICE: "Office",
            CAFE: "Café: Guests",
            LIBRARY: "Library",
            VPN: "Work VPN",
        }
        # NetworkManager connection types other than Wi-Fi.
        self.types = {VPN: "vpn"}
        self.trusted = [OFFICE]
        # UUID of the connected network, or None.
        self.active = HOME
        self.slot = 2
        self.tools = {wifi.TOOL, sim.TOOL, calls.GAIN_TOOL, location.FAKE_TOOL, grants.TOOL}
        # The firewall also drops announcements outside trusted Wi-Fi.
        self.quiet = True
        # addr_assign_type of the Wi-Fi device: 3 set by NetworkManager.
        self.assign = "3"
        self.address = "02:00:5e:00:53:01"
        # NetworkManager's default, and by UUID the settings of the
        # networks that say it themselves (True/False by property).
        self.send_name_default = False
        self.send_name = {}
        # None: no Bluetooth controller.
        self.bluetooth = True
        self.paired = 2
        self.home = "/home/demo"
        # False: no flatpak command.
        self.flatpak = True
        # The location portal's table: accuracy by app id.
        self.location = {
            "org.example.Maps": "EXACT",
            "org.example.Chat": "NONE",
            "org.example.Weather": "CITY",
        }
        # What fp6-fake-location was last switched on with.
        self.fake_state = "point 48.1 11.5 5 10\n"
        # The document portal's files, as fp6-doc-grants lists them:
        # [id, app id or "", kept, app running, path], a line for each
        # app of a grant.
        self.grants = [
            ["aaaa1111", "org.example.Chat", False, False, "/home/demo/Pictures/Holiday.jpg"],
            ["bbbb2222", "org.example.Maps", True, True, "/home/demo/Maps"],
            ["bbbb2222", "org.example.Chat", True, False, "/home/demo/Maps"],
            ["cccc3333", "", False, False, "/home/demo/Documents/Old Letter.pdf"],
        ]
        # False: the document portal does not answer.
        self.portal = True
        self.user_calls = []
        self.gain = 1
        # Units by (name, user unit?): [active state, unit file state];
        # a unit not listed here does not exist.
        self.units = {
            (calls.IMSD, False): ["active", "enabled"],
            (calls.EARPIECE, True): ["active", "enabled"],
            (backup.SERVICE, False): ["inactive", "static"],
            (backup.TIMER, False): ["active", "enabled"],
            (android.CONTAINER, False): ["inactive", "disabled"],
            (apps.UPDATES, True): ["active", "enabled"],
            (apps.PORTAL, True): ["active", "static"],
            (push.SERVICE, True): ["active", "enabled"],
            (location.FAKE_UNIT, True): ["inactive", "disabled"],
            (grants.TIMER, True): ["inactive", "disabled"],
        }
        # The push distributor: status, provider, its URL, and the
        # registered apps as (token, service name, description).
        self.push_status = push.CONNECTED
        self.push_provider = push.NTFY
        self.push_url = "https://unifiedpush.kde.org/"
        self.push_clients = [
            ["demo-token-1", "org.example.Chat", "Matrix: @alex:example.org"],
            ["demo-token-2", "org.example.Mail", ""],
        ]
        self.app_names = {"org.example.Chat": "Chat", "org.example.Maps": "Maps"}
        # ntfy servers that answer /v1/health.
        self.ntfy_servers = {url for url, _, _ in push.PRESETS} | {"https://push.example.org"}
        self.push_calls = []
        # 2026-12-01 03:52 UTC.
        self.last_backup = 1796097120.0
        # Exit status and error text of the next change of a system unit.
        self.unit_error = None
        self.unit_calls = []
        # False: the first fp6-trusted-wlan, which only knows the
        # connected network.
        self.takes_uuid = True
        # False: a version that takes a UUID only after remove.
        self.adds_uuid = True
        # Exit status of the next command run as root (authentication
        # dismissed, tool failed); 0 lets it change the state.
        self.root_code = 0
        self.root_calls = []

    def executable(self, path):
        return path in self.tools

    def read(self, path):
        if path == wifi.LIST:
            return "".join(f"{uuid}\n" for uuid in self.trusted)
        if path == sim.SLOT_FILE:
            return f"{self.slot}\n"
        if path == calls.ENV:
            return f"# imsd\nGAIN={self.gain}\n"
        if path == wifi.FILTER:
            return "table inet filter {}\n" if self.quiet else None
        if path == "/sys/class/net/wlan0/addr_assign_type":
            return f"{self.assign}\n" if self.assign else None
        if path == "/sys/class/net/wlan0/address":
            return f"{self.address}\n"
        if path == location.FAKE_STATE:
            return self.fake_state
        return None

    def mtime(self, path):
        return self.last_backup if path == backup.LAST_SUCCESS else None

    def _systemctl(self, argv):
        """What systemctl answers and does: show, start, stop, restart,
        enable and disable, the last two also with --now."""
        user = "--user" in argv
        args = [a for a in argv[1:] if a != "--user"]
        verb, name = args[0], next(a for a in args[1:] if a.endswith((".service", ".timer")))
        unit = self.units.get((name, user))
        if verb == "show":
            load, active, file = ("loaded", *unit) if unit else ("not-found", "inactive", "")
            text = f"LoadState={load}\nActiveState={active}\nUnitFileState={file}\n"
            return Result(0, text, "")
        self.unit_calls.append(list(argv))
        if unit is None:
            return Result(5, "", f"Unit {name} not found.")
        if self.unit_error and not user:
            return Result(*self.unit_error)
        if verb in ("start", "restart"):
            # A started backup runs on; the other units are up at once.
            unit[0] = "activating" if "--no-block" in args else "active"
        if verb == "stop":
            unit[0] = "inactive"
        if verb in ("enable", "disable"):
            unit[1] = f"{verb}d"
            if "--now" in args:
                unit[0] = "active" if verb == "enable" else "inactive"
        return Result(0, "", "")

    def app_name(self, app_id):
        return self.app_names.get(app_id)

    def http_get(self, url, timeout=10):
        if url.endswith("/v1/health") and url[: -len("/v1/health")] in self.ntfy_servers:
            return Result(0, '{"healthy":true}', "")
        if url.startswith("https://www.example.org"):
            return Result(0, "<html></html>", "")
        if url.startswith("https://example.org"):
            return Result(HTTP_ERROR, "", "HTTP Error 404: Not Found")
        return Result(1, "", "connection refused")

    def _busctl(self, argv):
        """The distributor's management interface, as busctl answers it."""
        unit = self.units.get((push.SERVICE, True))
        if unit is None or unit[0] != "active":
            return Result(1, "", "Call failed: The name is not activatable\n")
        method = argv[argv.index(push.INTERFACE) + 1]
        if method == "setPushProvider":
            self.push_calls.append(argv[argv.index(method) :])
            self.push_provider = argv[argv.index(method) + 2]
            self.push_url = argv[argv.index("Url") + 2]
            return Result(0, "", "")
        answers = {
            "status": ("i", self.push_status),
            "errorMessage": ("s", ""),
            "pushProviderId": ("s", self.push_provider),
            "pushProviderConfiguration": ("a{sv}", {"Url": {"type": "s", "data": self.push_url}}),
            "registeredClients": ("a(sss)", self.push_clients),
        }
        kind, data = answers[method]
        return Result(0, json.dumps({"type": kind, "data": [data]}), "")

    def _nmcli_send_name(self, argv):
        """The connection's own values: read with -f, set with modify."""
        uuid = argv[argv.index("uuid") + 1]
        if "modify" in argv:
            self.user_calls.append(list(argv))
            settings = argv[argv.index("uuid") + 2 :]
            own = {
                key: value == "yes"
                for key, value in zip(settings[::2], settings[1::2], strict=True)
            }
            self.send_name.setdefault(uuid, {}).update(own)
            return Result(0, "", "")
        own = self.send_name.get(uuid, {})
        fields = argv[argv.index("-f") + 1].split(",")
        return Result(0, "".join(f"{key}:{int(own.get(key, -1))}\n" for key in fields), "")

    def _flatpak(self, argv):
        if not self.flatpak:
            return Result(NOT_FOUND, "", "flatpak: not found")
        if argv[1] == "permission-set":
            self.user_calls.append(list(argv))
            self.location[argv[4]] = argv[5]
            return Result(0, "", "")
        rows = ["location\tlocation\t\tEXACT,1700000000\t0x00"]
        rows += [f"location\tlocation\t{app}\t{acc},0\t0x00" for app, acc in self.location.items()]
        return Result(0, "\n".join(rows) + "\n", "")

    def _doc_grants(self, argv):
        """fp6-doc-grants list, keep, unkeep and remove."""
        if not self.portal:
            return Result(1, "", "fp6-doc-grants: the document portal does not answer\n")
        if argv[1] == "list":
            lines = [
                f"{doc}\t{app}\t{int(kept)}\t{int(running)}\t{path}\n"
                for doc, app, kept, running, path in self.grants
            ]
            return Result(0, "".join(lines), "")
        self.user_calls.append(list(argv))
        mine = [grant for grant in self.grants if grant[0] == argv[2]]
        if not mine:
            return Result(1, "", f"fp6-doc-grants: no grant with the id {argv[2]}\n")
        for grant in mine:
            if argv[1] == "remove":
                self.grants.remove(grant)
            else:
                grant[2] = argv[1] == "keep"
        return Result(0, "", "")

    def _bluetoothctl(self, argv):
        if self.bluetooth is None:
            return Result(1, "No default controller available\n", "")
        if argv[1] == "show":
            powered = "yes" if self.bluetooth else "no"
            return Result(0, f"Controller 00:00:5E:00:53:01 (public)\n\tPowered: {powered}\n", "")
        lines = [f"Device 00:00:5E:00:53:{n + 16:02X} Demo {n}" for n in range(self.paired)]
        return Result(0, "".join(f"{line}\n" for line in lines), "")

    def run(self, argv, timeout=20):
        if argv[0] == "busctl":
            return self._busctl(argv)
        if argv[0] == "nmcli" and "uuid" in argv:
            return self._nmcli_send_name(argv)
        if argv[0] == "NetworkManager":
            keys = ("ipv4.dhcp-send-hostname", "ipv6.dhcp-send-hostname")
            values = "" if self.send_name_default else "".join(f"{key}=0\n" for key in keys)
            return Result(0, f"[main]\ndhcp=internal\n\n[connection-privacy]\n{values}", "")
        if argv[0] == "flatpak":
            return self._flatpak(argv)
        if argv[0] == "bluetoothctl":
            return self._bluetoothctl(argv)
        if argv[0] == grants.TOOL:
            return self._doc_grants(argv)
        if argv[0] == location.FAKE_TOOL:
            self.user_calls.append(list(argv))
            self.units[(location.FAKE_UNIT, True)][0] = "active" if argv[1] == "on" else "inactive"
            return Result(0, "", "")
        if argv[0] == "nmcli" and "device" in argv:
            line = f"wlan0:wifi:{self.active}\n" if self.active else "wlan0:wifi:\n"
            return Result(0, line + "lo:loopback:\n", "")
        if argv[0] == "nmcli":
            lines = [
                f"{uuid}:{self.types.get(uuid, wifi.WIFI_TYPE)}:{name.replace(':', chr(92) + ':')}"
                for uuid, name in self.names.items()
            ]
            return Result(0, "\n".join(lines) + "\n", "")
        if argv[0] == wifi.TOOL:
            add = " [uuid]" if self.takes_uuid and self.adds_uuid else ""
            remove = " [uuid]" if self.takes_uuid else ""
            return Result(2, "", f"usage: fp6-trusted-wlan add{add}|remove{remove}|list|sync\n")
        if argv[0] == "systemctl":
            return self._systemctl(argv)
        if argv[0] == "mmcli":
            modem = {
                "3gpp": {"operator-name": "Example Mobile", "registration-state": "home"},
                "generic": {"state": "connected", "access-technologies": ["lte", "5gnr"]},
            }
            return Result(0, json.dumps({"modem": modem}), "")
        return Result(NOT_FOUND, "", f"{argv[0]}: not found")

    def run_as_root(self, argv, timeout=180):
        self.root_calls.append(list(argv))
        if self.root_code:
            return Result(self.root_code, "", "demo: failed")
        if argv[0] == wifi.TOOL:
            # As the tool: the UUID if it takes one, else the connected network.
            takes = self.takes_uuid and (argv[1] == "remove" or self.adds_uuid)
            uuid = argv[2] if takes and len(argv) > 2 else self.active
            if uuid is None:
                return Result(1, "", "no Wi-Fi network connected")
            if argv[1] == "add" and uuid not in self.trusted:
                self.trusted.append(uuid)
            if argv[1] == "remove" and uuid in self.trusted:
                self.trusted.remove(uuid)
        if argv[0] == calls.GAIN_TOOL:
            self.gain = int(argv[1])
        if argv[0] == sim.TOOL:
            self.slot = next(n for n, _, arg in sim.SLOTS if arg == argv[1])
        return Result(0, "", "")
