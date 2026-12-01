#!/usr/bin/env python3
"""Resolve cfg[0] (mode, 3 bits) and cfg[1] (fmt, 3 bits) at calls of the port set-up 0x63d54140.
Heuristic over the sweep listing: find 'add r2, sp, #B' and constant byte stores to [sp,#B] / [sp,#B+1]."""
import re, sys, collections
L = [l.split(" ", 2) for l in open(sys.argv[1])]
L = [(int(a, 16), m, o.strip() if len(x) > 2 else "") for x in L for a, m, o in [(x + [""])[:3]]]
target = sys.argv[2] if len(sys.argv) > 2 else "#0x63d54140"
idx = [i for i, (a, m, o) in enumerate(L) if m == "bl" and o == target]
res = collections.Counter(); unres = []
for i in idx:
    win = L[max(0, i - int(sys.argv[3] if len(sys.argv) > 3 else 60)):i]
    base = None; regs = {}; mem = {}
    for a, m, o in win:
        mm = re.match(r"(r\d), sp, #(0x[0-9a-f]+|\d+)$", o)
        if m in ("add", "add.w", "addw") and mm and mm[1] == "r2": base = int(mm[2], 0)
        mm = re.match(r"(r\d+|ip|lr), #(0x[0-9a-f]+|\d+)$", o)
        if m in ("movs", "mov.w", "mov", "movw") and mm: regs[mm[1]] = int(mm[2], 0)
        mm = re.match(r"(r\d+|ip|lr), \[sp(?:, #(0x[0-9a-f]+|\d+))?\]$", o)
        if m.startswith("strb") and mm and mm[1] in regs: mem[int(mm[2] or "0", 0)] = regs[mm[1]]
    if base is not None and base in mem:
        key = (mem.get(base), mem.get(base + 1)); res[key] += 1
        print(f"{L[i][0]:08x} mode={mem.get(base)} fmt={mem.get(base+1)}")
    else: unres.append(L[i][0])
print("summary (mode,fmt):", dict(res), "unresolved:", len(unres), "of", len(idx))
