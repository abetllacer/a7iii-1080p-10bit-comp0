#!/usr/bin/env python3
"""Map port-shadow table words (base 0x6439d87c) to (unit, sub-port) via the restore function 0x63a97980.
Tracks constants in registers, the table-word register loaded with ldr rX,[r5,#off], and the bl 0x63d54140 calls."""
import re, capstone
from avdis import data, BASE, rd32
TBL = 0x6439d87c
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
start, end = 0x63a97980, 0x63a98c80
regs, wordreg, out, flagsrc = {}, {}, [], {}
off = start - BASE
for i in md.disasm(data[off:end - BASE], start):
    m, o = i.mnemonic, i.op_str
    if m in ("tbh", "tbb"): continue
    mm = re.match(r"(\w+), \[pc, #(0x[0-9a-f]+|\d+)\]$", o)
    if m.startswith("ldr") and mm:
        regs[mm[1]] = ("lit", rd32(((i.address + 4) & ~3) + int(mm[2], 0))); continue
    mm = re.match(r"(\w+), pc$", o)
    if m == "add" and mm and isinstance(regs.get(mm[1]), tuple):
        regs[mm[1]] = (regs[mm[1]][1] + i.address + 4) & 0xffffffff; continue
    mm = re.match(r"(\w+), #(0x[0-9a-f]+|\d+)$", o)
    if m in ("movs", "mov", "mov.w", "movw") and mm:
        regs[mm[1]] = int(mm[2], 0); wordreg.pop(mm[1], None); continue
    mm = re.match(r"(\w+), (\w+)$", o)
    if m == "mov" and mm:
        regs[mm[1]] = regs.get(mm[2]); wordreg[mm[1]] = wordreg.get(mm[2]); continue
    mm = re.match(r"(\w+), \[(\w+)(?:, #(0x[0-9a-f]+|\d+))?\]$", o)
    if m in ("ldr", "ldr.w") and mm and isinstance(regs.get(mm[2]), int) and TBL - 0x100 <= regs[mm[2]] < TBL + 0x200:
        wordreg[mm[1]] = regs[mm[2]] + int(mm[3] or "0", 0) - TBL; regs.pop(mm[1], None); continue
    if m == "ubfx":
        a = [x.strip() for x in o.split(",")]
        if a[1] in wordreg: wordreg[a[0]] = wordreg[a[1]]; regs.pop(a[0], None)
        continue
    if m == "bl" and o == "#0x63d54140":
        out.append((i.address, regs.get("r0"), regs.get("r1"), wordreg.get("r3")))
        for r in ("r0", "r1", "r2", "r3", "ip"): regs.pop(r, None); wordreg.pop(r, None)
        continue
    if m.startswith("bl"):
        for r in ("r0", "r1", "r2", "r3", "ip"): regs.pop(r, None); wordreg.pop(r, None)
for a, u, s, w in out:
    print(f"{a:08x} unit={u if u is None else hex(u)} sub={s} word=tbl+{w if w is None else hex(w)} ({'' if w is None else hex(TBL + w)})")
