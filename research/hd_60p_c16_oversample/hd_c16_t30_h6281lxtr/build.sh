#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
python="${PYTHON:-$root/research/tools/re_venv/bin/python}"
cflags=(
  -target arm-linux-gnueabi -mcpu=cortex_a5-neon-vfp2-vfp3-vfp4 -marm -mno-unaligned-access
  -std=gnu11 -Os -Wall -Wextra -Werror -fPIC -shared -nostdlib -ffreestanding -fno-builtin
  -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables -fvisibility=hidden
  -fomit-frame-pointer -fno-ident -Wl,-soname,libJit.so -Wl,--no-undefined -Wl,-z,now
  -Wl,--build-id=none -Wl,-z,max-page-size=4096 -g0 -s
)
for m in 0:dump 1:apply 2:putback; do
  "$python" -m ziglang cc "${cflags[@]}" -DMODE="${m%%:*}" "$here/m3c16_t30h6281lxtr.c" -o "$here/libJit_c16_t30h6281lxtr_${m#*:}.so"
done
shasum -a 256 "$here"/libJit_c16_t30h6281lxtr_{dump,apply,putback}.so
