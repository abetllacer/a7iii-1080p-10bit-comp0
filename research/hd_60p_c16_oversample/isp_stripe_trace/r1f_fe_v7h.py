#!/usr/bin/env python3
"""v7h = v7e post-CamArc FE records BYTE FOR BYTE + pre-CamArc R input crop shifted -8 sensor px (-2 quads).

Why v7f and v7g tripped CamCore Start Error 0x820a:
  - v7e (ratio 8128, ee 872, R margin 36) logged 0x820a = 0, Lost CAMOUT_V = 0, 0/1979 repeated frames,
    but had a 4.03-px horizontal gap at x=967|968 because floor4(872 * 8128 / 4096) = 1728 != c16 input split 1736.
  - v7f (ee 876, R margin 32) and v7g (ratio 8084, ee 880, R margin 28) both fixed the seam on camera,
    but both tripped 0x820a (~18 fps laggy) because they altered R margin (36 -> 32/28) and R post-resize fields.

Exact pre-CamArc input-split mechanism verified across 6K, 5K, and c16 in av-cam.bin (4.04):
  - DFE streams one unified 3904-wide RAW image; CamIn (+0x13a = 415) splits R at quad 416 (ea = 416*4 = 1664).
  - Pre-CamArc crop window (+0x19e/+0x1a6/+0x1ae = q_st, +0x1a2/+0x1aa/+0x1b2/+0x1ce = q_en) crops q_st quads
    off the left of R:
      6K : ea=2848, q_st=2 (8 px)  -> ec=2856, q_en=793 -> width = 792 quads = 3168 px = R[+0x03c]
      5K : ea=2304, q_st=0 (0 px)  -> ec=2304, q_en=679 -> width = 680 quads = 2720 px = R[+0x03c]
      c16: ea=1664, q_st=6 (24 px) -> ec=1688, q_en=549 -> width = 544 quads = 2176 px = R[+0x03c]
    Inner window (+0x1b6..+0x1ba): c16 stock 68..549 -> width = 482 quads = 1928 px = R[+0x014].
    Effective input split entering CamArc = ec + 48 = 1688 + 48 = 1736.

v7h fix (Option A — zero post-CamArc changes vs v7e):
  - Keep EVERY v7e post-CamArc field (ratio 8128x8128, ee 872, R margin 36, d0 1024, PFR, CamDcv1, CamDev1/2)
    100% BYTE-FOR-BYTE IDENTICAL to v7e (proven 0x820a = 0, 0 dropped frames, 1.0000 square pixels!).
  - Shift c16 R's pre-CamArc crop window by -2 quads (-8 sensor px):
      R[+0x0ec]                     : 1688 -> 1680 (= ea + 4*4)
      R[+0x19e, +0x1a6, +0x1ae]     :    6 ->    4 (0x000f30/38/08; safely > 6K's 2 and 5K's 0)
      R[+0x1a2, +0x1aa, +0x1b2, +0x1ce]: 549 -> 547 (width stays 547 - 4 + 1 = 544 quads = 2176 px)
      R[+0x1b6]                     :   68 ->   66 (0x000e28; offset 66 - 4 = 62 quads unchanged)
      R[+0x1ba]                     :  549 ->  547 (0x000e2c; inner width 547 - 66 + 1 = 482 quads = 1928 px)
  - New effective input split = 1680 + 48 = 1728 == floor4(872 * 8128 / 4096) -> seam residual = 0.000 sensor px!
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r1f_fe_gen as G  # noqa: E402
import r1f_fe_v7f as F  # noqa: E402

RATIO = 8128
SPLIT_IN = 1728
Q_SHIFT = -2  # -2 quads = -8 sensor px

PRE_CROP_OFFS = (
    0x19e, 0x1a2,
    0x1a6, 0x1aa,
    0x1ae, 0x1b2,
    0x1b6, 0x1ba,
    0x1ce,
)


def build_v7h(ratio=RATIO):
    res = F.build_v7e(ratio)
    R, nr = res["R"]["new"], res["R"]["notes"]
    assert R[0x0ec // 2] == 1688, R[0x0ec // 2]
    R[0x0ec // 2] = 1688 + Q_SHIFT * 4
    nr[0x0ec] = f"v7h R pre-CamArc crop start px = ea(1664) + 4*4 = {R[0x0ec // 2]} (input split 1736 -> 1728)"
    for o in PRE_CROP_OFFS:
        old = R[o // 2]
        R[o // 2] = old + Q_SHIFT
        nr[o] = f"v7h R pre-CamArc crop quad {old} -> {old + Q_SHIFT} (-8 sensor px, width unchanged)"
    # Sanity invariants: widths entering CamArc and inner window are 100% preserved
    assert (R[0x1a2 // 2] - R[0x19e // 2] + 1) * 4 == R[0x03c // 2] == 2176
    assert (R[0x1ba // 2] - R[0x1b6 // 2] + 1) * 4 == R[0x014 // 2] == 1928
    assert R[0x0ee // 2] == 872
    assert R[0x05c // 2] == 36 and R[0x456 // 2] == 36
    assert abs(F.seam_residual_px(R, ratio, split_in=SPLIT_IN)) < 1e-6
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    v7e, v7h = F.build_v7e(), build_v7h()
    for nm, res, sp in (("v7e", v7e, 1736), ("v7h", v7h, SPLIT_IN)):
        L, R = res["L"]["new"], res["R"]["new"]
        print(f"{nm}: ratio {RATIO} ee {R[0xee // 2]} margin {R[0x05c // 2]}/{R[0x456 // 2]} "
              f"ec {R[0xec // 2]} q_st {R[0x19e // 2]} q_en {R[0x1a2 // 2]} "
              f"split_in {sp} seam_res {F.seam_residual_px(R, RATIO, split_in=sp):+.3f} px "
              f"total {G.total_width(L, R)} crop {G.crop_windows(L, R)}")
    print("v7h vs v7e field changes (ONLY pre-CamArc R input crop!):")
    for s in "LR":
        for i, (x, y) in enumerate(zip(v7e[s]["new"], v7h[s]["new"])):
            if x != y:
                print(f"  {s} +{i * 2:#05x}: {x} -> {y}   ({v7h[s]['notes'].get(i * 2, '')})")
    blocks = []
    for s in "LR":
        blocks += G.blocks(G.C16[s], v7h[s]["stock"], v7h[s]["new"])
    print(f"v7h FE patch: {len(blocks)} blocks, {sum(len(b[1]) // 2 for b in blocks)} bytes")
    if a.json:
        doc = {
            "variant": "v7h",
            "ratio_h": RATIO,
            "ratio_v": RATIO,
            "ee": v7h["R"]["new"][0xee // 2],
            "r_margin": v7h["R"]["new"][0x05c // 2],
            "split_in": SPLIT_IN,
            "total_width": G.total_width(v7h["L"]["new"], v7h["R"]["new"]),
            "blocks": [{"va": hex(v), "stock": sh, "new": nh} for v, sh, nh in blocks],
        }
        with open(a.json, "w") as f:
            json.dump(doc, f, indent=1)
        print("wrote", a.json)


if __name__ == "__main__":
    main()
