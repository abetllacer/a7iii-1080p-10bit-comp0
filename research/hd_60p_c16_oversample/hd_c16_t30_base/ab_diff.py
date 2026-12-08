#!/usr/bin/env python3
"""A/B diff of two K2 Movie-mode k2dump folders (read-only, offline).

usage: python3 ab_diff.py <folder_A_baseline> <folder_B_t30> [--max 40]

For every mem_<name>_0x<va>.bin present in both folders, prints the 32-bit
words that differ (va, A, B), up to --max per region. Then a short camlog
summary: [DrvSgc0Start] modes and the count of key error strings.
"""
import argparse, os, re, struct, sys
from collections import Counter

KEYS = ("pbl_aif", "ParamSetError", "2ndParamSetError", "Lost CAMOUT_V",
        "S-Ele Refresh", "0x820a", "820a", "error")


def regions(folder):
    out = {}
    for f in sorted(os.listdir(folder)):
        m = re.match(r"mem_(.+)_0x([0-9a-fA-F]+)\.bin$", f)
        if m:
            out[m.group(1)] = (int(m.group(2), 16), os.path.join(folder, f))
    return out


def camlog(folder):
    text = ""
    for f in ("camlog_first.txt", "camlog_last.txt"):
        p = os.path.join(folder, f)
        if os.path.exists(p):
            text += open(p, errors="replace").read()
    modes = re.findall(r"DrvSgc0Start\][^\n]*?mode\s*[:=]?\s*(\d+)", text)
    counts = Counter({k: text.count(k) for k in KEYS})
    return modes, counts


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("a"); ap.add_argument("b")
    ap.add_argument("--max", type=int, default=40)
    a = ap.parse_args(argv)
    ra, rb = regions(a.a), regions(a.b)
    only = sorted(set(ra) ^ set(rb))
    if only:
        print("regions in only one folder:", ", ".join(only))
    total = 0
    for name in sorted(set(ra) & set(rb)):
        va, pa = ra[name]
        vb, pb = rb[name]
        da, db = open(pa, "rb").read(), open(pb, "rb").read()
        if va != vb:
            print(f"== {name}: base va differs 0x{va:08x} vs 0x{vb:08x}, skipped"); continue
        n = min(len(da), len(db)) & ~3
        diffs = [o for o in range(0, n, 4) if da[o:o + 4] != db[o:o + 4]]
        total += len(diffs)
        if not diffs and len(da) == len(db):
            continue
        print(f"== {name} @0x{va:08x}: {len(diffs)} differing words" +
              (f" (sizes {len(da)} vs {len(db)})" if len(da) != len(db) else ""))
        for o in diffs[:a.max]:
            wa, = struct.unpack_from("<I", da, o); wb, = struct.unpack_from("<I", db, o)
            print(f"   0x{va + o:08x} +0x{o:04x}  A {wa:08x}  B {wb:08x}"
                  f"  (u16 A {wa & 0xffff},{wa >> 16}  B {wb & 0xffff},{wb >> 16})")
        if len(diffs) > a.max:
            print(f"   ... {len(diffs) - a.max} more")
    print(f"\ntotal differing words: {total}")
    for tag, folder in (("A", a.a), ("B", a.b)):
        modes, counts = camlog(folder)
        print(f"camlog {tag}: modes {' '.join(modes) or '-'}")
        print("   " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
