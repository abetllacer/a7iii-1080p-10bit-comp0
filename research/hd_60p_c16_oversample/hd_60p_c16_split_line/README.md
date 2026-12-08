# hd_60p_c16_split_line — split test A for the c16 `CamCore Start Error 0x820a`

NTSC only, RAM-only, 13 blocks / 29 bytes. Live-view diagnostic, not a recording mod.

| Kit | c16 route | DFE line timing (DRV_H/TrsSGC0/OutSGC) | Frame timing (VdNum, periods) | Result |
|---|---|---|---|---|
| 4-block probe | yes | stock | stock (29.97p) | clean live view |
| **this kit** | yes | **528** | stock (29.97p) | ? |
| v4 59.94p / PAL 50p | yes | 528 / 628 | 60p / 50p | 0x820a |

- Clean live view → line timing is fine; the frame-rate change trips 0x820a.
- 0x820a → the DFE line-timing change trips it.

Recording is expected to freeze (60p encoder fed 29.97p), as with the probe. Don't press REC.

Contexts: NTSC slot 24 (`455×2640`), **t10[24] VdNum must be 2** (refuses if old v4/PAL frame timing is still in RAM), DFE tables, Imola 60p 50M row. G+0x3c must be 00.

```
./run_c16_split_line.sh {dump|apply|putback} --firmware-shown 4.04    # --dry-run to simulate
../../tools/re_venv/bin/python verify_and_emu.py                      # 9 Unicorn tests
```
SHA-256: dump `3bd4ed40…4655`, apply `8cb721e7…2b4c`, putback `44d2429c…1d6e`.
