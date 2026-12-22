from fp6_settings.nm_config import connection_default

KEY = "ipv4.dhcp-send-hostname"

# The order and format of `NetworkManager --print-config`, version 1.46.
PRINTED = f"""\
# NetworkManager configuration: /etc/NetworkManager/NetworkManager.conf

[main]
# dhcp=internal
plugins=keyfile

[connection]
{KEY}=1

[connection-first]
match-device=type:wifi
{KEY}=0

[connection-second]
{KEY}=1

# no-auto-default file "/var/lib/NetworkManager/no-auto-default.state"
"""


def test_first_section_wins_and_connection_is_last():
    assert connection_default(PRINTED, KEY, "wlan0") == "0"
    assert connection_default(PRINTED.replace("type:wifi", "type:gsm"), KEY, "wlan0") == "1"
    only = f"[connection]\n{KEY} = 0\n[connection-other]\nipv6.ip6-privacy=2\n"
    assert connection_default(only, KEY, "wlan0") == "0"


def test_no_default():
    assert connection_default("", KEY, "wlan0") is None
    assert connection_default(f"[main]\n{KEY}=0\n", KEY, "wlan0") is None
    assert connection_default(f"[connection]\n# {KEY}=0\n", KEY, "wlan0") is None
    assert connection_default("[connection]\nipv6.dhcp-send-hostname=0\n", KEY, "wlan0") is None


def test_match_device():
    def applies(match):
        text = f"[connection-a]\nmatch-device={match}\n{KEY}=0\n"
        return connection_default(text, KEY, "wlan0") == "0"

    for match in (
        "*",
        "wlan0",
        "type:wifi",
        "type:ethernet;type:wifi",
        "interface-name:wlan*",
        "interface-name:~wlan?",
        "interface-name:=wlan0",
        "except:type:ethernet",
    ):
        assert applies(match), match
    for match in (
        "",
        "eth0",
        "type:ethernet",
        "interface-name:=wlan*",
        "except:type:wifi",
        "*,except:interface-name:wlan0",
        "type:ethernet,except:type:gsm",
    ):
        assert not applies(match), match
