#!/bin/bash
# Builds the RAM-only T3 (pipeline 1 + 4K 24p 100M avc422 rows) apply/putback helpers.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
if [[ -n "${PYTHON:-}" ]]; then
  python="$PYTHON"
elif "$root/research/tools/re_venv/bin/python" -c "import ziglang" 2>/dev/null; then
  python="$root/research/tools/re_venv/bin/python"
elif [[ -x "$root/research/tools/.venv/bin/python" ]]; then
  python="$root/research/tools/.venv/bin/python"
else
  python="$(command -v python3)"
fi

cflags=(
  -target arm-linux-gnueabi -mcpu=cortex_a5-neon-vfp2-vfp3-vfp4 -marm -mno-unaligned-access
  -std=gnu11 -Os -Wall -Wextra -Werror -fPIC -shared -nostdlib -ffreestanding -fno-builtin
  -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables -fvisibility=hidden
  -fomit-frame-pointer -fident -Wl,-soname,libJit.so -Wl,--no-undefined -Wl,-z,now
  -Wl,--build-id=none -Wl,-z,max-page-size=4096 -g0 -s
)

"$python" -m ziglang cc "${cflags[@]}" -DMODE_APPLY=1 "$here/m3pipe1_422.c" -o "$here/libJit_pipe1_422_apply.so"
"$python" -m ziglang cc "${cflags[@]}" -DMODE_APPLY=0 "$here/m3pipe1_422.c" -o "$here/libJit_pipe1_422_putback.so"

shasum -a 256 "$here/libJit_pipe1_422_apply.so" "$here/libJit_pipe1_422_putback.so"
