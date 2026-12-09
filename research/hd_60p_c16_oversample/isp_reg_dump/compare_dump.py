#!/usr/bin/env python3
"""Compare a captured tenbit_avc_profiles helper result with verified firmware; offline only."""
import argparse
import hashlib
import json
from pathlib import Path
import re

EXPECTED_SHA = 'e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7'
EXPECTED_SIZE = 18_449_784
VA = 0x63e34054
OFFSET = 0x86e054
LENGTH = 148 * 100 + 4
MARKER = '== mem tenbit_avc_profiles va 0x63e34054 phys 0x03e34054 len 0x000039d4\n'

def extract_table(result):
    if result.count(MARKER) != 1:
        raise ValueError('table marker missing or repeated')
    start = result.index(MARKER) + len(MARKER)
    end = result.find('== end\n', start)
    if end < 0:
        raise ValueError('missing table end marker')
    raw = bytearray()
    for line in result[start:end].splitlines():
        match = re.fullmatch(r'0x([0-9a-f]{8}) ([0-9a-f]+)', line)
        if not match or int(match.group(1), 16) != VA + len(raw):
            raise ValueError('malformed or non-contiguous table dump')
        raw.extend(bytes.fromhex(match.group(2)))
        if len(raw) > LENGTH:
            raise ValueError('table is too long')
    if len(raw) != LENGTH:
        raise ValueError('incomplete table dump')
    return bytes(raw)

def compare(result, image):
    if len(image) != EXPECTED_SIZE or hashlib.sha256(image).hexdigest() != EXPECTED_SHA:
        raise ValueError('firmware size or SHA-256 mismatch')
    live = extract_table(result)
    stock = image[OFFSET:OFFSET + LENGTH]
    diffs = [{'virtual_address': f'0x{VA + i:08x}', 'row': i // 100 if i < 14800 else None,
              'offset_in_row': i % 100 if i < 14800 else None, 'firmware_byte': old, 'captured_byte': new}
             for i, (old, new) in enumerate(zip(stock, live)) if old != new]
    return {'table_length': LENGTH, 'captured_sha256': hashlib.sha256(live).hexdigest(),
            'firmware_table_sha256': hashlib.sha256(stock).hexdigest(), 'differences': diffs,
            'warning': 'This compares table bytes only; it does not establish the active row or genuine 10-bit precision.'}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('result', type=Path, help='saved helper result text')
    p.add_argument('firmware', type=Path, help='original av-cam.bin')
    args = p.parse_args()
    try:
        report = compare(args.result.read_text(), args.firmware.read_bytes())
    except (OSError, UnicodeError, ValueError) as exc:
        p.exit(2, f'Refused: {exc}\n')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
