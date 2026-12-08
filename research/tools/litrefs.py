#!/usr/bin/env python3
"""Find Thumb pc-relative literal loads (ldr / ldr.w) of a literal-pool address. usage: litrefs.py <pool_va> [...]"""
import struct, sys
from disasm import DATA, BASE
T = {int(a, 16) for a in sys.argv[1:]}
for off in range(0, len(DATA) - 4, 2):
    pc = BASE + off
    h1, h2 = struct.unpack_from("<HH", DATA, off)
    if (h1 & 0xF800) == 0x4800:
        t = ((pc + 4) & ~3) + (h1 & 0xFF) * 4
        if t in T: print(f"0x{pc:08x} ldr r{(h1>>8)&7} <- 0x{t:08x}")
    if (h1 & 0xFF7F) == 0xF85F:
        imm = h2 & 0xFFF
        t = ((pc + 4) & ~3) + (imm if h1 & 0x80 else -imm)
        if t in T: print(f"0x{pc:08x} ldr.w r{h2>>12} <- 0x{t:08x}")
