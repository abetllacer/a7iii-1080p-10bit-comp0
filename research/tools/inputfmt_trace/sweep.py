#!/usr/bin/env python3
"""Linear Thumb sweep of av-cam.bin to a text listing (skips undecodable halfwords)."""
import sys, capstone
from avdis import data, BASE
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
end = int(sys.argv[1], 0) if len(sys.argv) > 1 else len(data)
out = open(sys.argv[2] if len(sys.argv) > 2 else "sweep.txt", "w")
off = 0
while off < end:
    n = 0
    for i in md.disasm_lite(data[off:min(end, off + 0x10000)], BASE + off):
        out.write(f"{i[0]:08x} {i[2]} {i[3]}\n"); n += i[1]
    off += n if n else 2
