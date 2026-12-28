#!/usr/bin/env bash
set -euo pipefail
# On disposable Ubuntu runners use the same per-app user namespace profile
# as the desktop installation, restricted to this one test executable.
if [[ -z "${1:-}" ]]; then
  app=$(cd desktop && node -p "require('electron')" | tail -1)
  set -- "$app" "$PWD/desktop"
fi
if [[ $(cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns 2>/dev/null || true) == 1 ]]; then
  profile=$(mktemp)
  sed "s|/opt/fortune-chess/Fortune Chess|$(realpath "$1")|" packaging/fortune-chess.apparmor > "$profile"
  sudo apparmor_parser -a "$profile"
  trap 'sudo apparmor_parser -R "$profile" && rm -f "$profile"' EXIT
fi
python desktop_test.py "$@"
