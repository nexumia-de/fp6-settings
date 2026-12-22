"""Defaults for connections in NetworkManager's configuration, from the
output of `NetworkManager --print-config`. No GTK."""

from fnmatch import fnmatchcase

_PREFIX = "connection"


def _matches(spec, device):
    """One entry of match-device for the Wi-Fi device `device`. Forms not
    listed here (mac:, driver:, …) do not match."""
    if spec in ("*", "type:wifi", device):
        return True
    kind, _, name = spec.partition(":")
    if kind != "interface-name":
        return False
    if name.startswith("="):
        return name[1:] == device
    return fnmatchcase(device, name.removeprefix("~"))


def _applies(match_device, device):
    """match-device of a section; None (no such line) is every device.
    "except:" wins, and a list of only those matches everything else."""
    if match_device is None:
        return True
    specs = [spec.strip() for spec in match_device.replace(";", ",").split(",") if spec.strip()]
    without = [spec.removeprefix("except:") for spec in specs if spec.startswith("except:")]
    if any(_matches(spec, device) for spec in without):
        return False
    wanted = [spec for spec in specs if not spec.startswith("except:")]
    return any(_matches(spec, device) for spec in wanted) or bool(without and not wanted)


def parse_sections(text):
    """[(name, {key: value})] of the [connection*] sections, the one
    NetworkManager asks first at the front. It prints them in that order,
    except [connection]: printed first, asked last (nm-config-data.c,
    _nm_config_data_log_sort and _match_section_infos_construct)."""
    sections = []
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            values = {}
            if line[1:-1].startswith(_PREFIX):
                sections.append((line[1:-1], values))
        elif "=" in line and not line.startswith("#"):
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip()
    return sorted(sections, key=lambda section: section[0] == _PREFIX)


def connection_default(text, key, device):
    """The value of `key` for connections on the Wi-Fi device `device`
    that do not set it themselves, or None."""
    for _, values in parse_sections(text):
        if key in values and _applies(values.get("match-device"), device):
            return values[key]
    return None
