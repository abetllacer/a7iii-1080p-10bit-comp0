#!/usr/bin/env python3
"""List reads of a struct offset in an address range, with the next instructions (to classify the test).
Usage: comp_readers.py OFFSET LO HI [N]"""
import re, sys
off = sys.argv[1]; lo = int(sys.argv[2], 0); hi = int(sys.argv[3], 0); n = int(sys.argv[4]) if len(sys.argv) > 4 else 6
L = [l.rstrip("\n") for l in open(__import__("os").environ.get("SWEEP_TXT", "sweep.txt"))]
pat = re.compile(r"^(\w+) (ldrb|ldrb\.w|ldr|ldr\.w|ldrsb\.w|ldrh\.w|ldrh) (\w+), \[(?!pc|sp)\w+, #%s\]$" % off)
for i, l in enumerate(L):
    a = int(l.split()[0], 16)
    if not (lo <= a < hi): continue
    m = pat.match(l)
    if m:
        print("==", l); [print("     ", x) for x in L[i + 1:i + 1 + n]]
