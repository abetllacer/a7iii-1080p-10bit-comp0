# Sony A7 III (`ILCE-7M3` fw `4.04`): 1080p uncompressed 4:2:2 → 10-bit-coded H.264

A **RAM-only** patch that makes the A7 III record 1080p as **H.264 High 4:2:2, 10-bit-coded**, fed from an **uncompressed 4:2:2** buffer instead of the camera's lossy internal compression. This is an open research project.

> [!CAUTION]
> **Not true 10-bit.** The image reaching the encoder is still **8-bit** (256 levels). You get cleaner colour and less compression damage, not the extra tonal steps of a real 10-bit camera. [Why →](RESEARCH_LOG.md#research-log-what-we-tried)

> [!IMPORTANT]
> **RAM-only, firmware `4.04` only.** Nothing is flashed. A 10 s battery pull returns the camera to 100 % stock. Every run checks the firmware identity and the exact stock bytes before writing, and refuses if anything differs. Use at your own risk.

---

## What you get

| | Stock XAVC S HD | With this patch |
|---|---|---|
| Buffer before the encoder | AIC-compressed (lossy) | **Uncompressed** |
| Colour in the file | 4:2:0 | **4:2:2** |
| Encoder precision | 8-bit | **10-bit** (`yuv422p10le`) |
| Real tonal levels from the sensor | 256 (8-bit) | 256 (8-bit) |
| Modes | – | 1920×1080, **24p / 25p / 30p / 60p, 50M** |

## Status (2026-12-01)

- ✅ **Works:** the 1080p patch above, tested on camera. The hardened launcher and helper (safer checks and clearer results, 2026-12-01) were also verified on camera the same day: `RESULT: SUCCESS`, clean 1080p High 4:2:2 `yuv422p10le` clips at 24p and 60p.
- ❌ **Genuine 10-bit:** not reachable so far. The codec can take 10-bit input, but nothing in the camera writes 10-bit samples. Forcing it gives a garbage picture.
- ❌ **4K uncompressed:** blocked (frames too large for the camera's buffers; internal compression re-enabled every frame).
- 🔬 **In progress:** sharper, oversampled 1080p made from the 4K sensor readout (24/25/30p). Not in this repo yet.

All findings, failed routes and evidence: **[RESEARCH_LOG.md](RESEARCH_LOG.md)**.

---

## How to run it

### 1. Prepare the camera (once)
1. Menu:
   - **File Format** `XAVC S HD`
   - **Record Setting** `24p`, `25p`, `30p` or `60p` **50M**
   - **Proxy Recording** `Off`
   - **USB Connection** `Mass Storage`
2. Power switch **OFF 3 s → ON**, so the settings stick.
3. Mode dial on **M**. Then connect USB.

### 2. Install and apply

**macOS** (Python 3.9+):
```bash
cd macos && chmod +x *.command && ./setup.command
```
```bash
./apply_10bit_1080p.command
```
Enter your macOS password (so `libusb` can reach the camera), then type `YES`. Optional, no camera needed: `./dry_run.command`.

**Windows** (Windows 10/11, Python 3.10+, [Zadig](https://zadig.akeo.ie/)):
1. Run `windows\setup.cmd`.
2. Run `windows\apply_10bit_1080p.cmd` and type `YES`.
3. **First run only:** when the camera switches to service mode (`054C:0336`), bind **`libusb-win32`** to it in Zadig (Options → List All Devices). Leave Mass Storage (`054C:0C02`) alone.

**It must end with `RESULT: SUCCESS`.** If it says `RESULT: FAILED`, stop: see [If it fails](#if-it-fails).

### 3. Activate: power cycle, not battery pull
Unplug USB. Turn the power switch **OFF for 5 s, then ON**. **Don't pull the battery:** that erases the patch.
*(The patch is written from the camera's Linux side; this power cycle makes the separate real-time core reload the patched code.)*

### 4. Record and check
Dial to **Movie**, record a clip, then:
```bash
ffprobe -v error -select_streams v:0 -show_entries stream=profile,pix_fmt,width,height -of default=nw=1 C0001.MP4
```
Expect `profile=High 4:2:2`, `pix_fmt=yuv422p10le`, `1920`×`1080`, and a clean picture.

### 5. Back to stock
Pull the battery for **10 s**, or run `macos/putback_stock.command` / `windows\putback_stock.cmd`.

---

## If it fails

| Message | What to do |
|---|---|
| `RESULT: FAILED` + `NOT DONE: … nothing written` | Nothing changed. Check the camera is on **4.04**, the menu settings are as above and the dial is on **M**. Then retry. |
| `RESULT: FAILED` + `NOT DONE: … every change undone and read back` | The camera is back to how it was before the run. Retry once. If it repeats, open an issue with the output. |
| `!! UNDO INCOMPLETE` | **Pull the battery for 10 s.** That restores stock. |
| Green / garbled clip, freeze | Pull the battery for 10 s and report what happened. |

Each run saves its full report in a session folder (path printed at the end). [What every line means →](RESEARCH_LOG.md#reading-the-result)

## Is it safe? What gets written?
- The patch is written to the camera's **RAM only**.
- To run code at all, Sony's service loader temporarily puts the helper file on the camera's service work partition. The launcher deletes it in the same session and confirms it's gone. A file left by an interrupted run is never loaded on its own, and the next run cleans it up.
- Details: [How one run works](RESEARCH_LOG.md#how-one-run-works-and-what-is-written-outside-ram) · [What the patch changes](RESEARCH_LOG.md#what-hd_comp0-changes-patchm3hd_comp0c-24-ram-blocks)

---

## Repository
| Path | Contents |
|---|---|
| `patch/` | Patch source, build script, SHA-256-pinned helpers, launcher |
| `macos/`, `windows/` | Set-up and one-click scripts, USB service runner |
| `research/` | Research tools and evidence ([overview](RESEARCH_LOG.md#research-tools-for-proof-and-reproduction)) |
| [`RESEARCH_LOG.md`](RESEARCH_LOG.md) | Full findings, failed routes, next steps, technical reference |

## Credits
Built on **[ArcaneLantern/a7iii-open-gate-test](https://github.com/ArcaneLantern/a7iii-open-gate-test)** (USB service-mode loader, RAM-only runner, `libJit` toolchain) and **[sony-pmca-re](https://github.com/ma1co/sony-pmca-re)**. Thanks to the author of the 2026-11-30 static trace and to everyone reviewing the code.

## Help wanted
Have an A7 III on 4.04? Test it against stock and open an Issue with your **original clips**, recording settings, picture profile and `ffprobe` output. Corrections are just as welcome as results.
