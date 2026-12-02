#!/bin/bash
# HD 120p 100M -> High 4:2:2 10-bit 200M. Usage:
#   ./run_hd120_avc422.sh {dump|apply|putback} --dry-run
#   ./run_hd120_avc422.sh {dump|apply|putback} --firmware-shown 4.04     (asks for sudo; talks to the camera)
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
step="${1:-}"
case "$step" in
  dump|apply|putback) shift ;;
  *) echo "Usage: $0 {dump|apply|putback} [--dry-run | --firmware-shown 4.04]" >&2; exit 1 ;;
esac
for arg in "$@"; do
  case "$arg" in
    --dry-run|--list) exec "$python" -I -B "$here/run_hd120_avc422.py" "$step" "$@" ;;
  esac
done
exec sudo "$python" -I -B "$here/run_hd120_avc422.py" "$step" --go "$@"
