#!/bin/bash
# Builds the RAM-only encoder-only InputFormat 2 apply/putback helpers.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
python="${PYTHON:-python3}"   # needs: pip install ziglang==0.17.1 (or the version you have; hashes may differ)

cflags=(
  -target arm-linux-gnueabi -mcpu=cortex_a5-neon-vfp2-vfp3-vfp4 -marm -mno-unaligned-access
  -std=gnu11 -Os -Wall -Wextra -Werror -fPIC -shared -nostdlib -ffreestanding -fno-builtin
  -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables -fvisibility=hidden
  -fomit-frame-pointer -fident -Wl,-soname,libJit.so -Wl,--no-undefined -Wl,-z,now
  -Wl,--build-id=none -Wl,-z,max-page-size=4096 -g0 -s
)

"$python" -m ziglang cc "${cflags[@]}" -DMODE_APPLY=1 "$here/m3enc_if2.c" -o "$here/libJit_enc_if2_apply.so"
"$python" -m ziglang cc "${cflags[@]}" -DMODE_APPLY=0 "$here/m3enc_if2.c" -o "$here/libJit_enc_if2_putback.so"

shasum -a 256 "$here/libJit_enc_if2_apply.so" "$here/libJit_enc_if2_putback.so"
