#!/bin/bash
# Builds the RAM-only HD 120p 100M avc422 (200M) dump / apply / putback helpers; never contacts a camera.
# Needs a Python with `ziglang` (repo venv research/tools/re_venv, or set PYTHON=...).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
if [[ -n "${PYTHON:-}" ]]; then
  python="$PYTHON"
elif [[ -x "$root/research/tools/re_venv/bin/python" ]]; then
  python="$root/research/tools/re_venv/bin/python"
else
  python="$(command -v python3)"
fi
cflags=(
  -target arm-linux-gnueabi -mcpu=cortex_a5-neon-vfp2-vfp3-vfp4 -marm -mno-unaligned-access
  -std=gnu11 -Os -Wall -Wextra -Werror -fPIC -shared -nostdlib -ffreestanding -fno-builtin
  -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables -fvisibility=hidden
  -fomit-frame-pointer -fno-ident -Wl,-soname,libJit.so -Wl,--no-undefined -Wl,-z,now
  -Wl,--build-id=none -Wl,-z,max-page-size=4096 -g0 -s
)
for m in 0:dump 1:apply 2:putback; do
  "$python" -m ziglang cc "${cflags[@]}" -DMODE="${m%%:*}" "$here/m3hd120_avc422.c" -o "$here/libJit_hd120_avc422_${m#*:}.so"
done
shasum -a 256 "$here"/libJit_hd120_avc422_{dump,apply,putback}.so
