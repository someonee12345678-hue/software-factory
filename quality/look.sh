#!/usr/bin/env bash
# Installs the pinned browser driver, then opens the page with the network cut off.
# Uses the Chrome that GitHub's machine already has.
set -euo pipefail
python3 -m venv "$RUNNER_TEMP/look"
"$RUNNER_TEMP/look/bin/pip" install -q --disable-pip-version-check --no-deps --only-binary=:all: --require-hashes -r factory/quality/browser.lock
sudo -n unshare --net -- sudo -n -u "$USER" env -i HOME="$HOME" PATH="$PATH" \
  "$RUNNER_TEMP/look/bin/python" -m factory.quality.browser_check "$1" "$2"
