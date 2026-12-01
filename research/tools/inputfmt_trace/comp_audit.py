#!/usr/bin/env python3
"""Classify every byte read of a comp field: how is the loaded register tested?
Follows the register (and simple moves/stack spills) up to N instructions."""
import re, sys
L = []
for l in open(__import__("os").environ.get("SWEEP_TXT", "sweep.txt")):
    p = l.rstrip("\n").split(" ", 2)
    L.append((int(p[0], 16), p[1], p[2] if len(p) > 2 else ""))
def classify(i, r, n=40):
    regs = {r}; spills = set()
    for a2, m2, o2 in L[i + 1:i + 1 + n]:
        ops = [x.strip() for x in o2.split(",")]
        if m2 in ("cmp", "cmp.w") and ops[0] in regs:
            return f"cmp #{int(o2.split('#')[1], 0)}" if "#" in o2 else "cmp reg"
        if m2 in ("cbz", "cbnz") and ops[0] in regs: return "cmp #0"
        if m2 in ("tst", "tst.w") and ops[0] in regs: return "tst " + ops[1]
        if m2 in ("mov", "movs") and len(ops) == 2 and ops[1] in regs: regs.add(ops[0]); continue
        if m2.startswith("str") and ops[0] in regs and "sp" in o2: spills.add(o2.split("[sp")[1]); continue
        if m2.startswith("ldr") and "sp" in o2 and o2.split("[sp")[-1] in spills: regs.add(ops[0]); continue
        if m2.startswith("str") and ops[0] in regs: return "stored " + o2
        if m2.startswith("bl"):
            live = [x for x in ("r0", "r1", "r2", "r3") if x in regs]
            if live: return f"arg {live} to {o2}"
            regs -= {"r0", "r1", "r2", "r3", "ip", "lr"}
            continue
        if ops and ops[0] in regs and not m2.startswith(("str", "cmp", "tst")): regs.discard(ops[0])
        if not regs: return "dead"
    return "unresolved"
off, lo, hi = sys.argv[1], int(sys.argv[2], 0), int(sys.argv[3], 0)
pat = re.compile(r"^(\w+), \[(?!pc|sp)\w+, #%s\]$" % off)
for i, (a, m, o) in enumerate(L):
    if lo <= a < hi and m.startswith("ldrb"):
        mm = pat.match(o)
        if mm: print(f"{a:08x} {m} {o:28s} -> {classify(i, mm[1])}")
