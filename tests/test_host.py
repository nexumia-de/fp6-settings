from fp6_settings.host import NOT_FOUND, TIMED_OUT, Host


def test_run_returns_status_and_output():
    result = Host().run(["sh", "-c", "echo out; echo err >&2; exit 3"])
    assert (result.code, result.out, result.err) == (3, "out\n", "err\n")
    assert not result.ok


def test_run_uses_the_c_locale():
    assert Host().run(["sh", "-c", "echo $LC_ALL"]).out == "C\n"


def test_run_replaces_bytes_that_are_not_text():
    assert Host().run(["printf", "a\\377b\\n"]).out == "a\ufffdb\n"


def test_missing_program_and_timeout_do_not_raise():
    assert Host().run(["/nonexistent/program"]).code == NOT_FOUND
    assert Host().run(["sleep", "5"], timeout=0.1).code == TIMED_OUT


def test_read_and_executable(tmp_path):
    host = Host()
    path = tmp_path / "file"
    path.write_text("2\n")
    assert host.read(path) == "2\n"
    assert host.read(tmp_path / "missing") is None
    assert not host.executable(path)
    assert host.executable("/bin/sh")


def test_http_get_and_app_name_do_not_raise():
    assert Host().http_get("not a url").code == 1
    assert Host().http_get("http://127.0.0.1:9/", timeout=2).code == 1
    assert Host().app_name("org.example.NoSuchApp") is None
    assert Host().home.startswith("/")
