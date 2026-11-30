#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")" || exit 1
if [[ ! -x ".venv/bin/python" ]]; then
  echo "Run ./setup.command first to create macos/.venv."
  read -r -p "Press Return to close. "
  exit 1
fi
".venv/bin/python" -I -B "../patch/run_hd_comp0.py" apply --dry-run "$@"
echo
read -r -p "Press Return to close. "
