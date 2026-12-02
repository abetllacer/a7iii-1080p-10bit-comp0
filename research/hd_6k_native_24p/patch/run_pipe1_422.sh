#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
if [[ -x "$root/macos/.venv/bin/python" ]]; then
  python="$root/macos/.venv/bin/python"
elif [[ -x "$root/research/tools/.venv/bin/python" ]]; then
  python="$root/research/tools/.venv/bin/python"
else
  python="$(command -v python3)"
fi

if [[ "${1:-}" == "" ]]; then
  echo "Usage: $0 {apply|putback} [--dry-run]" >&2
  exit 1
fi

has_mode=0
for arg in "$@"; do
  case "$arg" in
    --dry-run|--selftest|--list)
      exec "$python" "$here/run_pipe1_422.py" "$@"
      ;;
    --go)
      has_mode=1
      ;;
  esac
done

if [[ "$has_mode" -eq 0 ]]; then
  exec sudo "$python" "$here/run_pipe1_422.py" --go "$@"
fi
exec sudo "$python" "$here/run_pipe1_422.py" "$@"
