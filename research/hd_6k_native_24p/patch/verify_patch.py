#!/usr/bin/env python3
"""Offline check for hd_6k_native_24p (25 RAM blocks). Needs Sony's av-cam.bin 4.04 (not distributed here):
set AVCAM_BIN=/path/to/av-cam.bin. Checks:
1. every code/rodata block's stock bytes equal the firmware file (the yc_mode_* rows are .data built at boot: skipped);
2. no forbidden address (G+0x3c 0x6433ccac, 0x635d6106, 0x63957d66, 0x63957fe2) is a block;
3. exactly 25 blocks."""
import os, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
BASE = 0x635c6000

def blocks(src):
    arrays = {m.group(1): bytes(int(x, 16) for x in re.findall(r"0x([0-9a-f]{2})", m.group(2)))
              for m in re.finditer(r"static const u8 (\w+)\[\d+\]\s*=\s*\{([^}]*)\}", src)}
    return {m.group(1): (int(m.group(2), 16), arrays[m.group(3)], arrays[m.group(4)])
            for m in re.finditer(r'\{"(\w+)",\s*0x([0-9a-f]+)u,\s*\d+,\s*(\w+),\s*(\w+)\}', src)}

mine = blocks((HERE / "m3pipe1_422.c").read_text())
ok = len(mine) == 25
print("blocks:", len(mine), "OK" if ok else "EXPECTED 25")
forbidden = {0x6433ccac, 0x635d6106, 0x63957d66, 0x63957fe2}
hit = [n for n, (va, st, _t) in mine.items() if any(va <= f < va + len(st) for f in forbidden)]
print("forbidden hit:", hit or "none"); ok &= not hit
fw = os.environ.get("AVCAM_BIN")
if not fw or not Path(fw).is_file():
    print("AVCAM_BIN not set: firmware stock-byte check SKIPPED")
else:
    data = Path(fw).read_bytes()
    for name, (va, st, _tg) in mine.items():
        if name.startswith("yc_mode_"):
            continue
        cur = data[va - BASE:va - BASE + len(st)]
        good = cur == st
        print(f"{name} {va:#x} file={cur.hex()} stock={st.hex()} {'OK' if good else 'STOCK MISMATCH'}")
        ok &= good
print("VERIFY", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
