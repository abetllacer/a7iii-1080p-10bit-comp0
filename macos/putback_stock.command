#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")" || exit 1
if [[ ! -x ".venv/bin/python" ]]; then
  echo "Run ./setup.command first to create macos/.venv."
  read -r -p "Press Return to close. "
  exit 1
fi
if ! sudo ".venv/bin/python" -I -B "../patch/run_hd_comp0.py" putback --go --firmware-shown 4.04 "$@"; then
  echo
  echo "Put-back NOT confirmed. Pull the battery for 10 seconds to restore stock RAM."
  read -r -p "Press Return to close. "
  exit 1
fi
echo
echo "Put-back confirmed: stock bytes read back in RAM."
echo
read -r -p "Press Return to close. "
