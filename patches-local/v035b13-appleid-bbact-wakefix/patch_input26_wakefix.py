"""Patch bbtest27 input26-service TOUCH_MODE_WAKE (0xfe) path to send HID_USAGE_POWER.

Redirects 0x100005200 (TOUCH_MODE_WAKE + TOUCH_DOWN) to a cave at 0x100009280
inside the zero-padded tail of __TEXT, emits HID_USAGE_POWER (0x30) down+up on
the consumer buttons service (x24), sets fingers[t.finger].state = 1, and jumps
back to the read() loop at 0x1000050e4. Re-signs arm64e ad-hoc with the original
com.apple.private.hid.client.event-dispatch entitlement.
"""
import hashlib
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

PATCH_VA = 0x100005200
CAVE_VA = 0x100009280
BACK_VA = 0x1000050E4


def enc_b(from_va: int, to_va: int) -> int:
    diff = to_va - from_va
    assert diff % 4 == 0
    return 0x14000000 | ((diff >> 2) & 0x3FFFFFF)


def enc_bl(from_va: int, to_va: int) -> int:
    diff = to_va - from_va
    assert diff % 4 == 0
    return 0x94000000 | ((diff >> 2) & 0x3FFFFFF)


def enc_cbz_x0(from_va: int, to_va: int) -> int:
    diff = to_va - from_va
    assert diff % 4 == 0
    return 0xB4000000 | (((diff >> 2) & 0x7FFFF) << 5)


def enc_bge(from_va: int, to_va: int) -> int:
    diff = to_va - from_va
    assert diff % 4 == 0
    return 0x5400000A | (((diff >> 2) & 0x7FFFF) << 5)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(f"usage: {sys.argv[0]} <input26-service> <output>")
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    data = bytearray(src.read_bytes())

    assert data[PATCH_VA - 0x100000000 : PATCH_VA - 0x100000000 + 4].hex() == "e083c73c"
    cave_off = CAVE_VA - 0x100000000
    assert all(b == 0 for b in data[cave_off : cave_off + 128]), "cave not empty"

    def u32(va: int) -> int:
        return struct.unpack_from("<I", data, va - 0x100000000)[0]

    insns = []
    cur = CAVE_VA

    def emit(word: int) -> None:
        nonlocal cur
        insns.append(word)
        cur += 4

    emit(0x52800035)                  # mov  w21, #1 (down=1, then 0)
    loop_va = cur
    emit(u32(0x100005148))            # ldr  x1, [sp, #0x78] (t.time)
    emit(0xD2800000)                  # mov  x0, #0
    emit(u32(0x100005158))            # mov  w2, #0xc (HID_PAGE_CONSUMER)
    emit(0x52800603)                  # mov  w3, #0x30 (HID_USAGE_POWER)
    emit(0x2A1503E4)                  # mov  w4, w21
    emit(u32(0x10000515C))            # mov  w5, #0
    emit(enc_bl(cur, 0x1000080BC))    # bl   _IOHIDEventCreateKeyboardEvent
    cbz_idx = len(insns)
    cbz_va = cur
    emit(0)                           # cbz  x0, skip_va
    emit(0xF9004BE0)                  # str  x0, [sp, #0x90]
    emit(u32(0x10000516C))            # mov  w1, #4 (FIELD_IS_BUILT_IN)
    emit(u32(0x100005170))            # mov  w2, #1
    emit(enc_bl(cur, 0x1000080FC))    # bl   _IOHIDEventSetIntegerValue
    emit(u32(0x100005178))            # mov  x0, x24 (buttons)
    emit(0xF9404BE1)                  # ldr  x1, [sp, #0x90]
    emit(u32(0x100005180))            # mov  x2, #0
    emit(enc_bl(cur, 0x100007474))    # bl   _dispatch_input_event
    emit(0xF9404BE0)                  # ldr  x0, [sp, #0x90]
    emit(enc_bl(cur, 0x100007FFC))    # bl   _CFRelease
    skip_va = cur
    insns[cbz_idx] = enc_cbz_x0(cbz_va, skip_va)
    emit(0x710006B5)                  # subs w21, w21, #1
    emit(enc_bge(cur, loop_va))       # b.ge loop_va
    for w_va in (0x100005240, 0x100005244, 0x100005248, 0x10000524C, 0x100005250):
        emit(u32(w_va))               # fingers[t.finger].state = 1
    emit(enc_b(cur, BACK_VA))         # b    0x1000050e4

    for i, w in enumerate(insns):
        struct.pack_into("<I", data, cave_off + i * 4, w)
    struct.pack_into("<I", data, PATCH_VA - 0x100000000, enc_b(PATCH_VA, CAVE_VA))

    ent = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
\t<key>com.apple.private.hid.client.event-dispatch</key>
\t<true/>
</dict>
</plist>
"""
    dst.write_bytes(data)
    with tempfile.NamedTemporaryFile("w", suffix=".plist", delete=False) as tf:
        tf.write(ent)
        ent_path = tf.name
    subprocess.run(["codesign", "-f", "-s", "-", "--entitlements", ent_path, str(dst)], check=True)
    print(f"OK {dst} size={dst.stat().st_size} sha256={hashlib.sha256(dst.read_bytes()).hexdigest()} insns={len(insns)}")


if __name__ == "__main__":
    main()
