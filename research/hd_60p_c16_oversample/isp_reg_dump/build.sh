#!/bin/bash
# Builds only the read-only ARM CamCore dump helper; never contacts a camera.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
python="${PYTHON:-python3}"
helper="$root/windows/tools/camera_tests/K2_open_gate/helper"
"$python" -m ziglang cc -target arm-linux-gnueabi -mcpu=cortex_a5-neon-vfp2-vfp3-vfp4 -marm -mno-unaligned-access \
  -std=gnu11 -Os -Wall -Wextra -Werror -fPIC -shared -nostdlib -ffreestanding -fno-builtin -fno-stack-protector \
  -fno-asynchronous-unwind-tables -fno-unwind-tables -fvisibility=hidden -fomit-frame-pointer -fno-ident \
  -Wl,-soname,libJit.so -Wl,--no-undefined -Wl,-z,now -Wl,--build-id=none -Wl,-z,max-page-size=4096 -g0 -s \
  -I"$helper" -DLEVEL=1 "$here/m3og_isp_reg_dump.c" -o "$here/libJit_isp_reg_dump.so"
shasum -a 256 "$here/libJit_isp_reg_dump.so"
wc -c < "$here/libJit_isp_reg_dump.so"
