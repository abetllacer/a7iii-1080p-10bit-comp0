# hd_60p_c16_split_a2 — split test A2 for the c16 `CamCore Start Error 0x820a`

NTSC only, RAM-only, 9 blocks / 21 bytes. Live-view diagnostic, not a recording mod.

| Kit | DRV_H / der | TrsSGC0 | OutSGC (DFE → ISP) | Frame timing | Result |
|---|---|---|---|---|---|
| 4-block probe | stock | stock | stock | stock | clean live view |
| split A | 528 / 28 | 527/327 | 528/512 | stock | 0x820a |
| **A2 (this)** | 528 / 28 | 527/327 | **stock 818/802** | stock | ? |

- Clean → OutSGC (the line rate into the ISP) trips 0x820a.
- 0x820a → the sensor drive (DRV_H) or DFE transfer (TrsSGC0) side trips it.

Contexts also require the whole OutSGC table (`0x63e17330`, 32 B) to be stock, so a leftover split-A patch is refused. Don't press REC (29.97p into the 60p encoder freezes).

```
./run_c16_split_a2.sh {dump|apply|putback} --firmware-shown 4.04    # --dry-run to simulate
../../tools/re_venv/bin/python verify_and_emu.py                    # 10 Unicorn tests
```
SHA-256: dump `c91e6019…9cd5`, apply `64b93b70…0ccd`, putback `56a33ed3…4c45`.
