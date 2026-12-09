#!/bin/bash
# Read-only USB runner for libJit_isp_reg_dump.so (same launcher pattern as the R1 kits' k2dump).
# Usage:
#   ./run_dump.sh --dry-run
#   ./run_dump.sh --firmware-shown 4.04          (asks for your password: sudo)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
if [[ -n "${PYTHON:-}" ]]; then
  python="$PYTHON"
elif [[ -x "$root/macos/.venv/bin/python" ]]; then
  python="$root/macos/.venv/bin/python"
elif [[ -x "$root/research/tools/.venv/bin/python" ]]; then
  python="$root/research/tools/.venv/bin/python"
else
  python="$(command -v python3)"
fi
for arg in "$@"; do
  case "$arg" in
    --dry-run|--list) exec "$python" -I -B "$here/run_isp_reg_dump.py" dump "$@" ;;
  esac
done
exec sudo "$python" -I -B "$here/run_isp_reg_dump.py" dump --go "$@"
