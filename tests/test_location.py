from fp6_settings import location
from fp6_settings.demo import DemoHost


def test_parse_permissions_skips_the_row_without_an_app():
    text = (
        "location\tlocation\t\tEXACT,15\t0x00\n"
        "location\tlocation\torg.example.A\tEXACT,20\t0x00\n"
        "location\tlocation\torg.example.B\tNONE,0\t0x00\n"
        "other\tlocation\torg.example.C\tEXACT,1\t0x00\n"
        "broken\n"
    )
    assert location.parse_permissions(text) == {"org.example.A": "EXACT", "org.example.B": "NONE"}
    assert location.parse_permissions("") == {}


def test_parse_fake_gives_the_arguments_for_on():
    assert location.parse_fake("point 48.1 11.5 5 10\n") == ["48.1", "11.5", "5", "10"]
    assert location.parse_fake("route 5\n") == ["route", location.FAKE_ROUTE, "5"]
    for text in (None, "", "point 1 2", "walk 1 2 3 4"):
        assert location.parse_fake(text) == []


def test_load_lists_apps_by_name():
    state = location.load(DemoHost())
    assert state.available and state.fake_available and not state.fake_on
    assert [(app.name, app.allowed) for app in state.apps] == [
        ("Chat", False),
        ("Maps", True),
        ("org.example.Weather", True),
    ]


def test_set_allowed_writes_the_portals_table():
    host = DemoHost()
    apps = {app.id: app for app in location.load(host).apps}
    location.set_allowed(host, apps["org.example.Chat"], True)
    location.set_allowed(host, apps["org.example.Chat"], True, "CITY")
    location.set_allowed(host, apps["org.example.Maps"], False)
    assert host.user_calls == [
        ["flatpak", "permission-set", "location", "location", app, accuracy, "0"]
        for app, accuracy in (
            ("org.example.Chat", "EXACT"),
            ("org.example.Chat", "CITY"),
            ("org.example.Maps", "NONE"),
        )
    ]
    assert not {a.id: a for a in location.load(host).apps}["org.example.Maps"].allowed


def test_fake_location_on_uses_the_stored_position():
    host = DemoHost()
    state = location.load(host)
    assert location.set_fake(host, state, True).ok
    assert host.user_calls == [[location.FAKE_TOOL, "on", "48.1", "11.5", "5", "10"]]
    state = location.load(host)
    assert state.fake_on
    location.set_fake(host, state, False)
    assert host.user_calls[-1] == [location.FAKE_TOOL, "off"]
    assert not location.load(host).fake_on


def test_load_without_flatpak_and_tool():
    host = DemoHost()
    host.flatpak = False
    host.tools = set()
    host.fake_state = None
    state = location.load(host)
    assert not state.available and state.apps == []
    assert not state.fake_available and state.fake_args == []
