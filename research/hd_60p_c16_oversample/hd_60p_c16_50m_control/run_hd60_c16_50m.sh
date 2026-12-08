#!/bin/bash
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
  probe)
    shift
    for arg in "$@"; do
      case "$arg" in
        --dry-run|--list) exec "$python" -I -B "$here/run_probe.py" "$@" ;;
      esac
    done
    exec sudo "$python" -I -B "$here/run_probe.py" --go "$@"
    ;;
  k2dump)
    shift
    k2="$root/windows/tools/camera_tests/K2_open_gate/m3og.py"
    for arg in "$@"; do
      case "$arg" in
        --dry-run|--list) exec "$python" -I -B "$k2" dump "$@" ;;
      esac
    done
    exec sudo "$python" -I -B "$k2" dump --go "$@"
    ;;
  *) echo "Usage: $0 {dump|apply|putback|k2dump} [--dry-run | --firmware-shown 4.04]" >&2; exit 1 ;;
esac
for arg in "$@"; do
  case "$arg" in
    --dry-run|--list) exec "$python" -I -B "$here/run_hd60_c16_50m.py" "$step" "$@" ;;
  esac
done
exec sudo "$python" -I -B "$here/run_hd60_c16_50m.py" "$step" --go "$@"
