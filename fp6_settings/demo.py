"""A recorded phone for tests and screenshots: answers the commands the
settings run with invented data and keeps changes in memory, so the app
never shows or changes the real phone (docs/architecture.md, demo mode).
No GTK."""

import json

from fp6_settings import sim, wifi
from fp6_settings.host import NOT_FOUND, Result

HOME = "11111111-1111-4111-8111-111111111111"
OFFICE = "22222222-2222-4222-8222-222222222222"
CAFE = "33333333-3333-4333-8333-333333333333"


class DemoHost:
    def __init__(self):
        self.names = {HOME: "Home", OFFICE: "Office", CAFE: "Café: Guests"}
        self.trusted = [OFFICE]
        # UUID of the connected network, or None.
        self.active = HOME
        self.slot = 2
        self.tools = {wifi.TOOL, sim.TOOL}
        # False: the first fp6-trusted-wlan, which only knows the
        # connected network.
        self.takes_uuid = True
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
        return None

    def run(self, argv, timeout=20):
        if argv[0] == "nmcli" and "device" in argv:
            line = f"wlan0:wifi:{self.active}\n" if self.active else "wlan0:wifi:\n"
            return Result(0, line + "lo:loopback:\n", "")
        if argv[0] == "nmcli":
            lines = [
                f"{uuid}:{name.replace(':', chr(92) + ':')}" for uuid, name in self.names.items()
            ]
            return Result(0, "\n".join(lines) + "\n", "")
        if argv[0] == wifi.TOOL:
            arg = " [uuid]" if self.takes_uuid else ""
            return Result(2, "", f"usage: fp6-trusted-wlan add{arg}|remove{arg}|list|sync\n")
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
            uuid = argv[2] if self.takes_uuid and len(argv) > 2 else self.active
            if uuid is None:
                return Result(1, "", "no Wi-Fi network connected")
            if argv[1] == "add" and uuid not in self.trusted:
                self.trusted.append(uuid)
            if argv[1] == "remove" and uuid in self.trusted:
                self.trusted.remove(uuid)
        if argv[0] == sim.TOOL:
            self.slot = next(n for n, _, arg in sim.SLOTS if arg == argv[1])
        return Result(0, "", "")
