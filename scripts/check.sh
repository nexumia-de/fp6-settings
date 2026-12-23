#!/usr/bin/env bash
# The test and lint steps of this app's CI, in one command: run it before
# every push. The jobs test and lint of .github/workflows/tests.yml call
# it, so both run the same.
#
# Usage: scripts/check.sh [test [PYTEST-ARGUMENT...] | lint]
#
#   test     metadata, the tests, meson install and a start of the
#            installed app; with pytest arguments only those tests, e.g.
#            scripts/check.sh test tests/test_groups.py -k undo
#   lint     Ruff at the version requirements-dev.txt pins
#   (none)   both
#
# Checks out phosh-toolkit at the commit the submodule toolkit/ pins and
# installs missing apt packages. Without apt (the phone) nothing is
# installed, and the app runs on the session's own bus and display.
# After phosh-toolkit's examples/check.sh.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

packages=(
  python3-pytest python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
  gir1.2-soup-3.0 gir1.2-secret-1 librsvg2-common
  xvfb xauth dbus appstream desktop-file-utils meson ninja-build
)

# A Git hook inherits GIT_DIR, which would redirect the submodule commands.
# shellcheck disable=SC2046  # a list of names
unset $(git rev-parse --local-env-vars)

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

run_tests() {
  # Only when needed, so that two runs side by side do not meet at Git's lock.
  [[ $(git submodule status toolkit) == " "* ]] ||
    git submodule update --init toolkit

  local python=/usr/bin/python3 session=()
  if command -v apt-get >/dev/null; then
    toolkit/scripts/apt-install.sh "${packages[@]}"
    # PyGObject comes from apt and belongs to the distribution's Python;
    # the cloud hosts point python3 at another one.
    python=/usr/bin/$(sed -n 's/^default-version = //p' /usr/share/python3/debian_defaults)
    # Own bus, display and runtime directory, away from a real session's
    # document portal. Not on the phone, where that is untried (AGENTS.md).
    session=(toolkit/scripts/test-session.sh)
  fi
  export PHOSH_TOOLKIT_TEST_KEYRING=memory

  if [[ $# -gt 0 ]]; then
    "${session[@]}" "$python" -m pytest -v "$@"
    return
  fi
  toolkit/scripts/precheck.sh
  "${session[@]}" "$python" -m pytest -v

  # The installed app with invented data: it must still run after five
  # seconds (timeout's status 124; 143 with BusyBox).
  printf "[binaries]\npython = '%s'\n" "$python" >"$work/python.ini"
  meson setup "$work/build" --native-file "$work/python.ini" --prefix="$work/prefix"
  meson install -C "$work/build"
  meson test -C "$work/build" --print-errorlogs
  local status=0
  FP6_SETTINGS_DEMO=1 "${session[@]}" \
    timeout 5 "$work/prefix/bin/fp6-settings" || status=$?
  if [[ $status -ne 124 && $status -ne 143 ]]; then
    echo "check: the installed app ended by itself (status $status); is it already open?" >&2
    return 1
  fi
}

run_lint() {
  python3 -m venv "$work/lint"
  "$work/lint/bin/pip" install -q --no-cache-dir -r requirements-dev.txt
  # As annotations on the pull request in CI.
  "$work/lint/bin/ruff" check ${GITHUB_ACTIONS:+--output-format github} .
  "$work/lint/bin/ruff" format --check .
}

case ${1:-} in
  test) run_tests "${@:2}" ;;
  lint) run_lint ;;
  '')
    run_lint
    run_tests
    ;;
  *)
    echo "usage: check.sh [test [PYTEST-ARGUMENT...] | lint]" >&2
    exit 2
    ;;
esac
echo "check: passed."
