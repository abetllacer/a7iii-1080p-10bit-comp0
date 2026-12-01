#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")" || exit 1
if [[ ! -x ".venv/bin/python" ]]; then
  echo "Run ./setup.command first to create macos/.venv."
  read -r -p "Press Return to close. "
  exit 1
fi

echo "================================================================"
echo " Sony A7 III (fw 4.04) - 1080p 10-bit 4:2:2 (comp=0) RAM Patch"
echo "================================================================"
echo "Before continuing, make sure on your camera:"
echo "  1. File Format = XAVC S HD | Record Setting = 24p/25p/30p/60p 50M"
echo "  2. Proxy Recording = Off   | USB Connection = Mass Storage"
echo "  3. Mode dial is on M (Stills) and USB is connected."
echo

if ! sudo ".venv/bin/python" -I -B "../patch/run_hd_comp0.py" apply --go --firmware-shown 4.04 "$@"; then
  echo
  echo "================================================================"
  echo " NOT APPLIED - the helper did not confirm success (see above)"
  echo "================================================================"
  echo "Do NOT power-cycle and record expecting 10-bit. Check the output above."
  echo "If it says UNDO INCOMPLETE, or you are unsure what state the camera is in,"
  echo "pull the battery for 10 seconds: that restores stock RAM."
  echo "================================================================"
  read -r -p "Press Return to close. "
  exit 1
fi

echo
echo "================================================================"
echo " CRITICAL NEXT STEPS - RTOS CACHE RELOAD (DO NOT PULL BATTERY!)"
echo "================================================================"
echo "libJit patched RAM from the Linux core, while the camera sensor"
echo "and SyncAICSetter run on a separate RTOS core. To flush the RTOS"
echo "L1 instruction cache so it executes the 10-bit patch:"
echo
echo "  1. Unplug the USB cable."
echo "  2. Turn the camera power switch OFF for 5 seconds, then ON."
echo "     (DO NOT pull the battery - battery pull clears RAM to stock!)"
echo "  3. Switch the dial to Movie and record a short test clip."
echo "  4. Verify your test clip in ffprobe / MediaInfo / your NLE:"
echo "       - H.264 High 4:2:2, yuv422p10le, 10-bit, clean image"
echo "================================================================"
read -r -p "Press Return to close. "
