#!/usr/bin/env python3
"""Resolve 'ldr rX,[pc,#i]; ... add rX,pc' string refs from a sweep listing. Usage: xref.py sweep.txt > refs.tsv"""
import sys, re
from avdis import rd32
ldr = re.compile(r"^(\w+) ldr(?:\.w)? (r\d+|ip|lr|sb|sl|fp), \[pc, #(0x[0-9a-f]+|\d+)\]")
add = re.compile(r"^(\w+) add (r\d+|ip|lr|sb|sl|fp), pc$")
pend = {}
for line in open(sys.argv[1]):
    m = ldr.match(line)
    if m:
        a = int(m[1], 16); lit = ((a + 4) & ~3) + int(m[3], 0)
        try: pend[m[2]] = (a, rd32(lit))
        except Exception: pass
        continue
    m = add.match(line)
    if m and m[2] in pend:
        a = int(m[1], 16); la, v = pend.pop(m[2])
        if a - la < 64: print(f"{a:08x}\t{(v + a + 4) & 0xffffffff:08x}")
