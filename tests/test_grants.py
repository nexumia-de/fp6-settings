from fp6_settings import grants
from fp6_settings.demo import DemoHost


def test_parse_list_joins_the_apps_of_a_grant():
    text = (
        "aaaa1111\torg.example.A\t0\t0\t/home/demo/Notes\n"
        "aaaa1111\torg.example.B\t1\t0\t/home/demo/Notes\n"
        "bbbb2222\t\t0\t1\t/home/demo/a b/Old Letter.pdf\n"
    )
    assert grants.parse_list(text) == [
        grants.Grant("aaaa1111", "/home/demo/Notes", ("org.example.A", "org.example.B"), True),
        grants.Grant("bbbb2222", "/home/demo/a b/Old Letter.pdf", (), False, True),
    ]
    assert grants.parse_list("") == []


def test_parse_list_skips_what_is_not_a_line_of_the_list():
    text = (
        "broken\n"
        "\torg.example.A\t0\t0\t/home/demo/NoId\n"
        "cccc3333\torg.example.A\tyes\t0\t/home/demo/Flag\n"
        "dddd4444\torg.example.A\t0\t0\t/home/demo/Tab\there\n"
        "eeee5555\torg.example.A\t0\t0\t/home/demo/Line\u2028Separator\r.txt\n"
    )
    assert grants.parse_list(text) == [
        grants.Grant("eeee5555", "/home/demo/Line\u2028Separator\r.txt", ("org.example.A",))
    ]


def test_name_is_the_last_part_of_the_path():
    assert grants.Grant("a", "/home/demo/Pictures/Holiday.jpg").name == "Holiday.jpg"
    assert grants.Grant("a", "/home/demo/Music/").name == "Music"
    assert grants.Grant("a", "/").name == "/"


def test_load_lists_grants_by_name_with_app_names():
    state = grants.load(DemoHost())
    assert state.available and state.timer.loaded and not state.timer.active
    assert [(g.name, g.apps, g.kept, g.running) for g in state.grants] == [
        ("Holiday.jpg", ("Chat",), False, False),
        ("Maps", ("Maps", "Chat"), True, True),
        ("Old Letter.pdf", (), False, False),
    ]


def test_folder_is_shown_from_the_home_directory():
    assert grants.folder("/home/demo/Pictures/Trip/Holiday.jpg", "/home/demo") == "~/Pictures/Trip"
    assert grants.folder("/home/demo/Music/", "/home/demo/") == "~"
    assert grants.folder("/home/demonstration/a", "/home/demo") == "/home/demonstration"
    assert grants.folder("/media/card/Films", "/home/demo") == "/media/card"
    assert grants.folder("/Films", "/home/demo") == "/"
    assert grants.folder("/", "") == "/"
    assert [grant.folder for grant in grants.load(DemoHost()).grants] == [
        "~/Pictures",
        "~",
        "~/Documents",
    ]


def test_changes_run_the_command_with_the_id():
    host = DemoHost()
    by_name = {grant.name: grant for grant in grants.load(host).grants}
    assert grants.set_kept(host, by_name["Holiday.jpg"], True).ok
    assert grants.set_kept(host, by_name["Maps"], False).ok
    assert grants.remove(host, by_name["Old Letter.pdf"]).ok
    assert host.user_calls == [
        [grants.TOOL, "keep", "aaaa1111"],
        [grants.TOOL, "unkeep", "bbbb2222"],
        [grants.TOOL, "remove", "cccc3333"],
    ]
    assert [(g.name, g.kept) for g in grants.load(host).grants] == [
        ("Holiday.jpg", True),
        ("Maps", False),
    ]
    assert not grants.remove(host, by_name["Old Letter.pdf"]).ok


def test_daily_clean_up_is_the_user_timer():
    host = DemoHost()
    assert grants.set_daily(host, True).ok
    assert host.unit_calls == [["systemctl", "--user", "enable", "--now", grants.TIMER]]
    timer = grants.load(host).timer
    assert timer.active and timer.enabled
    grants.set_daily(host, False)
    assert not grants.load(host).timer.active


def test_load_without_the_command_the_portal_or_the_timer():
    host = DemoHost()
    host.portal = False
    state = grants.load(host)
    assert not state.available and state.grants == []
    host.portal = True
    host.tools = set()
    host.units = {}
    state = grants.load(host)
    assert not state.available and state.grants == [] and not state.timer.loaded
    assert host.user_calls == []


def test_the_command_in_the_source_tree_is_the_repositorys():
    assert grants.TOOL.endswith("/host/fp6-doc-grants")
