"""host/fp6-doc-grants, run against a fake flatpak: the only programs in
its PATH are that fake and the few tools the script needs, so it can
never reach a real document portal. Invented ids, apps and paths."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "host" / "fp6-doc-grants"

# Answers from files in $FAKE, every call recorded in $FAKE/calls.
FLATPAK = """#!/bin/sh
echo "$*" >>"$FAKE/calls"
case "$1 $2" in
"documents --columns=id,application,origin")
	[ -e "$FAKE/down" ] && { echo "error: no portal" >&2; exit 1; }
	cat "$FAKE/documents" ;;
"documents --columns=id") cat "$FAKE/ids" ;;
"ps --columns=application") cat "$FAKE/ps" ;;
"document-unexport --doc-id")
	while read -r id; do
		[ "$id" = "$3" ] && { echo "error: failed" >&2; exit 1; }
	done <"$FAKE/failing"
	echo "$3" >>"$FAKE/unexported" ;;
*) exit 64 ;;
esac
"""

PHOTO = "/home/demo/Pictures/Holiday 2026/Beach (1).jpg"
MUSIC = "/home/demo/Music"
LETTER = "/home/demo/Documents/Letter.pdf"
NOTES = "/home/demo/Notes"


class Phone:
    def __init__(self, tmp_path):
        self.fake = tmp_path / "fake"
        bin_ = tmp_path / "bin"
        tools = tmp_path / "tools"
        for directory in (self.fake, bin_, tools):
            directory.mkdir()
        flatpak = bin_ / "flatpak"
        flatpak.write_text(FLATPAK)
        flatpak.chmod(0o755)
        for tool in ("cat", "mkdir", "mv", "rm", "rmdir", "sleep"):
            (tools / tool).symlink_to(shutil.which(tool))
        self.config = tmp_path / "config"
        self.env = {
            "PATH": f"{bin_}:{tools}",
            "HOME": str(tmp_path / "home"),
            "XDG_CONFIG_HOME": str(self.config),
            "XDG_RUNTIME_DIR": str(self.fake),
            "FAKE": str(self.fake),
            # The script must not depend on the user's language.
            "LANG": "de_DE.UTF-8",
        }
        self.keep = self.config / "fp6-doc-grants" / "keep"
        self.sh = shutil.which("sh")
        for name in ("ps", "failing", "unexported", "calls"):
            (self.fake / name).write_text("")
        self.documents(
            ("aaaa1111", ["org.example.Photos"], PHOTO),
            ("bbbb2222", ["org.example.Player"], MUSIC),
            ("cccc3333", [], LETTER),
            ("dddd_444", ["org.example.Notes", "org.example.Editor"], NOTES),
        )

    def documents(self, *grants):
        """As flatpak prints them: a line for each app of a grant, id
        and path only in the first; an empty app for a grant without."""
        lines = []
        for doc_id, apps, path in grants:
            lines.append(f"{doc_id}\t{apps[0] if apps else ''}\t{path}")
            lines += [f"\t{app}\t" for app in apps[1:]]
        self.raw("".join(f"{line}\n" for line in lines), [g[0] for g in grants])

    def raw(self, text, ids):
        (self.fake / "documents").write_text(text)
        (self.fake / "ids").write_text("".join(f"{i}\n" for i in ids))

    def running(self, *apps):
        (self.fake / "ps").write_text("".join(f"{app}\n" for app in apps))

    def start(self, *args, env=None):
        return subprocess.Popen(
            [self.sh, str(SCRIPT), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env or self.env,
        )

    def run(self, *args, env=None):
        process = self.start(*args, env=env)
        out, err = process.communicate()
        return subprocess.CompletedProcess(process.args, process.returncode, out, err)

    def ok(self, *args):
        done = self.run(*args)
        assert done.returncode == 0, done.stderr
        return done.stdout

    @property
    def unexported(self):
        return (self.fake / "unexported").read_text().split()

    @property
    def calls(self):
        return (self.fake / "calls").read_text().splitlines()


@pytest.fixture
def phone(tmp_path):
    return Phone(tmp_path)


def rows(text):
    return [line.split("\t") for line in text.splitlines()]


def test_list_has_a_line_for_each_grant_and_app(phone):
    phone.running("org.example.Player", "org.example.Other")
    assert rows(phone.ok("list")) == [
        ["aaaa1111", "org.example.Photos", "0", "0", PHOTO],
        ["bbbb2222", "org.example.Player", "0", "1", MUSIC],
        ["cccc3333", "", "0", "0", LETTER],
        ["dddd_444", "org.example.Notes", "0", "0", NOTES],
        ["dddd_444", "org.example.Editor", "0", "0", NOTES],
    ]
    assert phone.unexported == [] and not phone.keep.exists()


def test_list_without_grants(phone):
    phone.raw("No documents found\n", [])
    assert phone.ok("list") == ""
    phone.raw("", [])
    assert phone.ok("list") == ""
    assert phone.ok("clean") == "removed 0\n"


def test_clean_removes_what_is_not_kept_and_not_in_use(phone):
    phone.ok("keep", "aaaa1111")
    phone.running("org.example.Editor")
    assert phone.ok("clean") == "bbbb2222\ncccc3333\nremoved 2\n"
    # The grant without an app goes too; the one with a running app and
    # the kept one with spaces in its path stay.
    assert phone.unexported == ["bbbb2222", "cccc3333"]
    assert "document-unexport --doc-id bbbb2222" in phone.calls
    assert not [call for call in phone.calls if "permission" in call]


def test_clean_dry_run_removes_nothing(phone):
    assert phone.ok("clean", "--dry-run") == (
        "aaaa1111\nbbbb2222\ncccc3333\ndddd_444\nwould remove 4\n"
    )
    assert phone.unexported == []
    assert not [call for call in phone.calls if call.startswith("document-unexport")]


def test_a_grant_of_two_apps_is_removed_once(phone):
    assert "dddd_444\n" in phone.ok("clean")
    assert phone.unexported.count("dddd_444") == 1


def test_keep_is_by_app_and_path_and_survives_a_new_id(phone):
    phone.ok("keep", "aaaa1111")
    assert phone.keep.read_text() == f"org.example.Photos\t{PHOTO}\n"
    # Picked again: the same file under a new id, and once by another app.
    phone.documents(
        ("eeee5555", ["org.example.Photos"], PHOTO),
        ("ffff6666", ["org.example.Editor"], PHOTO),
    )
    assert [row[:3] for row in rows(phone.ok("list"))] == [
        ["eeee5555", "org.example.Photos", "1"],
        ["ffff6666", "org.example.Editor", "0"],
    ]
    assert phone.ok("clean") == "ffff6666\nremoved 1\n"


def test_keep_and_unkeep_cover_every_app_of_the_grant(phone):
    phone.ok("keep", "dddd_444")
    phone.ok("keep", "cccc3333")
    phone.ok("keep", "dddd_444")
    assert phone.keep.read_text() == (
        f"\t{LETTER}\norg.example.Notes\t{NOTES}\norg.example.Editor\t{NOTES}\n"
    )
    assert [row[2] for row in rows(phone.ok("list"))] == ["0", "0", "1", "1", "1"]
    assert phone.ok("clean") == "aaaa1111\nbbbb2222\nremoved 2\n"
    phone.ok("unkeep", "dddd_444")
    assert phone.keep.read_text() == f"\t{LETTER}\n"
    assert phone.unexported == ["aaaa1111", "bbbb2222"]


def test_a_keep_file_written_by_hand_without_a_last_line_break(phone):
    phone.keep.parent.mkdir(parents=True)
    phone.keep.write_text(f"org.example.Player\t{MUSIC}")
    assert rows(phone.ok("list"))[1][2] == "1"
    phone.ok("keep", "aaaa1111")
    assert phone.keep.read_text() == (f"org.example.Player\t{MUSIC}\norg.example.Photos\t{PHOTO}\n")


def test_remove_takes_one_grant_also_a_kept_one_in_use(phone):
    phone.ok("keep", "bbbb2222")
    phone.running("org.example.Player")
    assert phone.ok("remove", "bbbb2222") == ""
    assert phone.unexported == ["bbbb2222"]


def test_a_removed_grant_is_not_kept_when_it_is_picked_again(phone):
    phone.ok("keep", "aaaa1111")
    phone.ok("keep", "dddd_444")
    phone.ok("remove", "dddd_444")
    assert phone.keep.read_text() == f"org.example.Photos\t{PHOTO}\n"
    # The same folder under a new id.
    phone.documents(("eeee5555", ["org.example.Notes", "org.example.Editor"], NOTES))
    assert [row[2] for row in rows(phone.ok("list"))] == ["0", "0"]
    # A grant that was not kept leaves the file alone, and makes none.
    phone.keep.unlink()
    phone.ok("remove", "eeee5555")
    assert not phone.keep.exists()


def test_a_removal_that_fails_leaves_the_grant_kept(phone):
    phone.ok("keep", "bbbb2222")
    (phone.fake / "failing").write_text("bbbb2222\n")
    assert phone.run("remove", "bbbb2222").returncode == 1
    assert phone.keep.read_text() == f"org.example.Player\t{MUSIC}\n"


def test_keeping_side_by_side_loses_no_line(phone):
    ids = [f"grant{n}" for n in range(8)]
    phone.documents(*((i, ["org.example.Photos"], f"/home/demo/{i}") for i in ids))
    started = [phone.start("keep", i) for i in ids]
    for process in started:
        out, err = process.communicate()
        assert process.returncode == 0, err
    assert sorted(phone.keep.read_text().splitlines()) == [
        f"org.example.Photos\t/home/demo/{i}" for i in ids
    ]
    assert [path.name for path in phone.keep.parent.iterdir()] == ["keep"]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_a_keep_file_that_cannot_be_read_stops_everything(phone):
    phone.ok("keep", "aaaa1111")
    phone.keep.chmod(0)
    for args in (["clean"], ["clean", "--dry-run"], ["list"], ["remove", "bbbb2222"]):
        done = phone.run(*args)
        assert done.returncode == 1 and done.stdout == ""
        assert "cannot read" in done.stderr
    phone.keep.chmod(0o600)
    phone.keep.unlink()
    # Not a file at all.
    phone.keep.mkdir()
    done = phone.run("clean")
    assert done.returncode == 1 and "cannot read" in done.stderr
    assert phone.unexported == []


def test_unknown_and_odd_ids_reach_no_flatpak_command(phone):
    for verb in ("remove", "keep", "unkeep"):
        assert phone.run(verb, "zzzz9999").returncode == 1
        for odd in ("--help", "a b", "a;b", "../x", ""):
            done = phone.run(verb, odd)
            assert done.returncode == 1 and "not the id" in done.stderr
    assert phone.unexported == [] and not phone.keep.exists()
    assert not [call for call in phone.calls if call.startswith("document-unexport")]


def test_a_failing_removal_does_not_stop_the_others(phone):
    (phone.fake / "failing").write_text("bbbb2222\n")
    done = phone.run("clean")
    assert done.returncode == 1
    assert done.stdout == "aaaa1111\ncccc3333\ndddd_444\nremoved 3\n"
    assert "could not remove bbbb2222" in done.stderr
    assert phone.unexported == ["aaaa1111", "cccc3333", "dddd_444"]
    done = phone.run("remove", "bbbb2222")
    assert done.returncode == 1 and done.stdout == ""


def test_paths_with_odd_characters_are_data(phone):
    odd = "/home/demo/$(touch x) `y` * 'q' \"d\" \\n ; & | Ünï"
    phone.documents(("aaaa1111", ["org.example.Photos"], odd), ("bbbb2222", [], "/home/demo/ a "))
    assert rows(phone.ok("list")) == [
        ["aaaa1111", "org.example.Photos", "0", "0", odd],
        ["bbbb2222", "", "0", "0", "/home/demo/ a "],
    ]
    phone.ok("keep", "aaaa1111")
    phone.ok("keep", "bbbb2222")
    assert phone.keep.read_text() == f"org.example.Photos\t{odd}\n\t/home/demo/ a \n"
    assert phone.ok("clean") == "removed 0\n"
    assert not list(Path(phone.env["HOME"]).parent.glob("x"))


def test_a_path_with_a_tab_or_a_line_break_is_left_out(phone):
    # flatpak prints paths as they are: "Tab\there" and "Two\nlines",
    # the second made to look like a grant of its own, then like a
    # further app.
    phone.raw(
        "aaaa1111\torg.example.Photos\t/home/demo/Tab\there\n"
        "bbbb2222\torg.example.Player\t/home/demo/Two\n"
        "lines\n"
        "cccc3333\torg.example.Notes\t/home/demo/Three\n"
        "zzzz9999\t\t/home/demo/forged\n"
        "\torg.example.Forged\t\n"
        "dddd_444\t\t/home/demo/Fine\n",
        ["aaaa1111", "bbbb2222", "cccc3333", "dddd_444"],
    )
    done = phone.run("list")
    assert done.returncode == 0 and "left out" in done.stderr
    assert rows(done.stdout) == [["dddd_444", "", "0", "0", "/home/demo/Fine"]]
    assert phone.ok("clean") == "dddd_444\nremoved 1\n"
    assert phone.unexported == ["dddd_444"]


@pytest.mark.parametrize("forged_first", [True, False])
def test_a_line_break_followed_by_a_line_like_a_real_grant(phone, forged_first):
    # "Two\n<id of Notes>\t<app>\t/home/demo/x" is open to two apps, one
    # of them running: its further app must not go to the forged line,
    # or the folder would be taken from the running app.
    forged = (
        "aaaa1111\torg.example.Photos\t/home/demo/Two\n"
        "bbbb2222\torg.example.Photos\t/home/demo/x\n"
        "\torg.example.Player\t\n"
    )
    real = "bbbb2222\torg.example.Notes\t/home/demo/Notes\n"
    first = "cccc3333\t\t/home/demo/First\n"
    last = "dddd_444\t\t/home/demo/Last\n"
    phone.raw(
        first + (forged + real if forged_first else real + forged) + last,
        ["aaaa1111", "bbbb2222", "cccc3333", "dddd_444"],
    )
    phone.running("org.example.Player")
    done = phone.run("clean")
    assert done.returncode == 0 and "left out" in done.stderr
    # Also left out: the grant before the other line with that id.
    assert done.stdout == (
        "cccc3333\ndddd_444\nremoved 2\n" if forged_first else "dddd_444\nremoved 1\n"
    )
    assert not {"aaaa1111", "bbbb2222"} & set(phone.unexported)


def test_without_a_runtime_directory_nothing_is_removed(phone, tmp_path):
    # flatpak ps then lists no app although some run.
    unset = dict(phone.env)
    del unset["XDG_RUNTIME_DIR"]
    for env in (unset, dict(phone.env, XDG_RUNTIME_DIR=str(tmp_path / "missing"))):
        for args in (["clean"], ["clean", "--dry-run"], ["list"]):
            done = phone.run(*args, env=env)
            assert done.returncode == 1 and done.stdout == ""
            assert "cannot tell which apps are running" in done.stderr
    assert phone.unexported == [] and phone.calls == []


def test_without_flatpak_or_portal_nothing_is_removed(phone, tmp_path):
    (phone.fake / "down").write_text("")
    for args in (["list"], ["clean"], ["remove", "aaaa1111"], ["keep", "aaaa1111"]):
        done = phone.run(*args)
        assert done.returncode == 1 and done.stdout == ""
        assert "the document portal does not answer" in done.stderr
    empty = tmp_path / "empty"
    empty.mkdir()
    for args in (["list"], ["clean"]):
        done = phone.run(*args, env=dict(phone.env, PATH=str(empty)))
        assert done.returncode == 1 and "flatpak is not installed" in done.stderr
    assert phone.unexported == [] and not phone.keep.exists()


def test_unknown_apps_running_cannot_be_told(phone):
    # ps fails: nothing may be removed on a guess.
    (phone.fake / "ps").unlink()
    assert phone.run("clean").returncode == 1
    assert phone.unexported == []


def test_help_and_usage_change_nothing(phone):
    done = phone.run("--help")
    assert done.returncode == 0 and done.stdout.startswith("usage: fp6-doc-grants list")
    for args in ([], ["clean", "--now"], ["list", "x"], ["remove"], ["purge"]):
        done = phone.run(*args)
        assert done.returncode == 2 and done.stdout == ""
        assert done.stderr.startswith("usage:")
    assert phone.calls == []


def test_the_script_is_executable_and_posix_sh():
    assert os.access(SCRIPT, os.X_OK)
    assert SCRIPT.read_text().startswith("#!/bin/sh\n")
