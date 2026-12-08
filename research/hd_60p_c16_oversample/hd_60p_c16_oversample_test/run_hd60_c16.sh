#!/bin/bash
# APS-C 4K (c16 1:1) -> 1080p 59.94p High 4:2:2 194M (experiment, NTSC 4.04 only). Usage:
#   ./run_hd60_c16.sh {dump|apply|putback} --dry-run
#   ./run_hd60_c16.sh {dump|apply|putback} --firmware-shown 4.04     (asks for sudo; talks to the camera)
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
step="${1:-}"
case "$step" in
  dump|apply|putback) shift ;;
  *) echo "Usage: $0 {dump|apply|putback} [--dry-run | --firmware-shown 4.04]" >&2; exit 1 ;;
esac
for arg in "$@"; do
  case "$arg" in
    --dry-run|--list) exec "$python" -I -B "$here/run_hd60_c16.py" "$step" "$@" ;;
  esac
done
exec sudo "$python" -I -B "$here/run_hd60_c16.py" "$step" --go "$@"
