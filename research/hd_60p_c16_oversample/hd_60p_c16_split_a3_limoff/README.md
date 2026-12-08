# hd_60p_c16_split_a3_limoff — split A + ISP rate limiter OFF (NTSC, test only)

**Question:** is CamCore `0x820a` only the ISP rate limiter's status bit? If the limiter is disabled, does
split A (c16 with DRV_H 528) still fail?

## Why
- `0x820a` = `outer[+0x74]` (0x8000) `| 0x20a`, set at `0x63cca7ac` only when ISP MMIO `+0x47c` bit 0 is set
  (`0x63cd1d08` → `0x63cd1cae`). `+0x47c` is the limiter status; `+0x470` enable, `+0x474` value.
- The limiter is set up by `0x6377e764(lim, outer[+0x8c], cfg, flag)`. `flag = !outer[+0x71]`.
  `outer[+0x71]` is set in `0x6377b27c` from pipe-id mask `0x0fc00601` (`0x6377b3f4`): pipes 0, 9, 10, 22–27 run
  with the limiter OFF in stock firmware.
- Flag off → `0x63cd1d44` writes `+0x470 = 0` (disabled) and `lim+0xa8 = 0x100`.

## Patch (15 blocks / 37 bytes)
Split A's 13 blocks (see `../hd_60p_c16_split_line/`) plus:

| Block | VA | Stock | Target |
|---|---|---|---|
| `lim_off_cca8ca` | `0x63cca8f4` | `eor r3,r3,#1` (`83 f0 01 03`) | `movs r3,#0; nop` (`00 23 00 bf`) |
| `lim_off_ccb1ba` | `0x63ccb22a` | same | same |

`outer[+0x71]` and the mask stay stock, so the other `+0x71` users (`0x63cc9eb6`, `0x63ccb5ae`) are unchanged.
This disables the limiter for **every** pipeline while applied (test only; putback restores).
Never touches `0x635d6106` / `0x63957d66` / `0x63957fe2`; G+0x3c read-only.

## Offline checks
`../../tools/re_venv/bin/python verify_and_emu.py` — 10 tests, including Unicorn emulation of the patched flag
site and `0x63cd1d44` (stock: enable 1, value 0xff; A3: enable 0, value 0x100).

SHA-256: dump `6d9c163c…842e`, apply `a4baa396…06e7`, putback `33d7e642…a2cf`.

## Reading the result
- Clean APS-C 60p live view, no 0x820a → the limiter was the only gate. Next: watch the image for
  corruption (an ISP overrun with no limiter), then move on to frame timing (VdNum 1) for real 59.94p.
- Still 0x820a → `+0x47c` latches without the limiter armed: a real ISP throughput wall at this line rate.
- Other error / freeze → note it; putback; the limiter-off path is not usable as is.
