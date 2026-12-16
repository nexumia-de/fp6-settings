"""Push: the distributor's config files, its management interface through
DemoHost, and the server change. No real config and no real
distributor."""

from fp6_settings import push, push_config
from fp6_settings.demo import DemoHost
from fp6_settings.host import Host

SYSTEM = """# comment
[PushProvider]
Type=Ntfy

[Ntfy]
Url=https://unifiedpush.example.org/
"""

USER = """[Clients]
Tokens=token-a, token-b, token-c

[Ntfy-internal]
LastMessageId=xyz
Topics=topic-a, topic-b

[token-a]
Description="Matrix: @alex:example.org, phone"
Endpoint=https://unifiedpush.example.org/topic-a
ServiceName=org.example.Chat

[token-b]
ServiceName=org.example.Mail
"""


def test_parse_value_quotes_lists_and_escapes():
    assert push_config.parse_value(" plain ") == "plain"
    assert push_config.parse_value("a, b,c") == ["a", "b", "c"]
    assert push_config.parse_value('"x, y"') == "x, y"
    assert push_config.parse_value('" padded "') == " padded "
    assert push_config.parse_value(r'"say \"hi\"\n"') == 'say "hi"\n'
    assert push_config.parse_value("") == ""


def test_merged_files_give_provider_and_apps_without_tokens():
    config = push_config.merge(push_config.parse(USER), push_config.parse(SYSTEM))
    assert push_config.provider(config) == ("Ntfy", "https://unifiedpush.example.org/")
    # token-c has no section: left out.
    assert push_config.clients(config) == [
        ("org.example.Chat", "Matrix: @alex:example.org, phone"),
        ("org.example.Mail", ""),
    ]


def test_user_file_overrides_system_and_single_token():
    user = "[PushProvider]\nType=Gotify\n[Gotify]\nUrl=https://gotify.example.org\n"
    user += "[Clients]\nTokens=only\n[only]\nServiceName=org.example.Chat\n"
    config = push_config.merge(push_config.parse(user), push_config.parse(SYSTEM))
    assert push_config.provider(config) == ("Gotify", "https://gotify.example.org")
    assert push_config.clients(config) == [("org.example.Chat", "")]
    assert push_config.provider({}) == ("", "")
    assert push_config.clients({}) == []


def test_load_reads_the_files_when_the_distributor_is_stopped(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    (tmp_path / "KDE").mkdir()
    (tmp_path / "KDE" / "kunifiedpush-distributor.conf").write_text(USER)
    system = tmp_path / "system.conf"
    system.write_text(SYSTEM)
    monkeypatch.setattr(push_config, "SYSTEM", str(system))

    class StoppedHost(DemoHost):
        def read(self, path):
            return Host().read(path)

    host = StoppedHost()
    host.units[(push.SERVICE, True)][0] = "inactive"
    state = push.load(host)
    assert not state.running and state.available and state.status is None
    assert (state.provider, state.url) == ("Ntfy", "https://unifiedpush.example.org/")
    assert state.apps == [
        push.App("Chat", "Matrix: @alex:example.org, phone"),
        push.App("org.example.Mail", ""),
    ]


def test_load_from_the_running_distributor():
    state = push.load(DemoHost())
    assert state.running and state.status == push.CONNECTED
    assert (state.provider, state.url) == ("Ntfy", "https://unifiedpush.kde.org/")
    assert [app.name for app in state.apps] == ["Chat", "org.example.Mail"]


def test_not_installed():
    host = DemoHost()
    del host.units[(push.SERVICE, True)]
    state = push.load(host)
    assert not state.available and not state.running


def test_normalize():
    assert push.normalize(" ntfy.example.org/ ") == "https://ntfy.example.org"
    assert push.normalize("http://10.0.0.2:8080/push/") == "http://10.0.0.2:8080/push"
    for bad in (
        "",
        "ftp://x.org",
        "https://",
        "https://a b.org",
        "https://x.org/?a=1",
        "https://x.org:99999",
    ):
        assert push.normalize(bad) is None, bad


def test_set_server_checks_health_then_calls_set_push_provider():
    host = DemoHost()
    state = push.load(host)
    assert push.set_server(host, state, "ntfy.sh/").ok
    assert host.push_calls == [
        ["setPushProvider", "sa{sv}", "Ntfy", "2", "Url", "s", "https://ntfy.sh"]
        + ["AuthMethod", "s", "None"]
    ]
    assert push.load(host).url == "https://ntfy.sh"


def test_set_server_refuses_without_a_change():
    host = DemoHost()
    state = push.load(host)
    # The same server with another spelling: nothing is sent.
    assert push.set_server(host, state, "https://unifiedpush.kde.org").ok
    assert push.set_server(host, state, "not a url").err == "Not a server address"
    assert push.set_server(host, state, "https://down.example.org").err == (
        "The server cannot be reached"
    )
    assert push.set_server(host, state, "https://www.example.org").err == (
        "This is not an ntfy server"
    )
    assert push.set_server(host, state, "https://example.org").err == ("This is not an ntfy server")
    host.units[(push.SERVICE, True)][0] = "inactive"
    stopped = push.load(host)
    assert push.set_server(host, stopped, "https://ntfy.sh").err == (
        "The push service is not running"
    )
    assert host.push_calls == []
