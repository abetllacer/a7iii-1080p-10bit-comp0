#!/bin/bash
# Read-only ISP rate-limiter probe (c16 0x820a). Usage:
#   ./run_c16_limprobe.sh --dry-run
#   ./run_c16_limprobe.sh --firmware-shown 4.04      (asks for sudo; talks to the camera)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
if [[ -n "${PYTHON:-}" ]]; then
  python="$PYTHON"
elif [[ -x "$root/research/tools/.venv/bin/python" ]]; then
  python="$root/research/tools/.venv/bin/python"
else
  python="$(command -v python3)"
fi
for arg in "$@"; do
  case "$arg" in
    --dry-run|--list) exec "$python" -I -B "$here/run_c16_limprobe.py" dump "$@" ;;
  esac
done
exec sudo "$python" -I -B "$here/run_c16_limprobe.py" dump --go "$@"
