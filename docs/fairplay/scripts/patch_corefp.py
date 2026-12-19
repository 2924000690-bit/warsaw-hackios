#!/usr/bin/env python3
import struct, os, shutil

p = "/mnt/d/2/doubao/warsaw/fp_out_win/CoreFP_ios.dylib"
bak = "/mnt/d/2/doubao/warsaw/fp_out_win/bak/CoreFP_ios.dylib.orig"
if not os.path.exists(bak):
    shutil.copy(p, bak)
    print("backup made")
raw = bytearray(open(bak, "rb").read())
OLD = b"/System/Library/Frameworks/CoreFoundation.framework/Versions/A/CoreFoundation\x00"
NEW = b"/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation\x00"
ncmds, sizeofcmds = struct.unpack_from("<II", raw, 16)
off = 32
patched = 0
has_sig = False
for _ in range(ncmds):
    cmd, cmdsize = struct.unpack_from("<II", raw, off)
    if cmd == 0x1d:
        has_sig = True
    if cmd in (0x0c, 0x80000018, 0x8000001f, 0x80000023, 0x20):
        so = struct.unpack_from("<I", raw, off + 8)[0]
        nm = bytes(raw[off + so: off + cmdsize]).split(b"\x00", 1)[0]
        if nm == OLD[:-1]:
            assert len(NEW) <= cmdsize - so
            raw[off + so: off + so + len(NEW)] = NEW
            patched += 1
            print("patched dylib cmd at", hex(off), "cmdsize", cmdsize)
    off += cmdsize
print("patched", patched, "has_sig", has_sig)
open(p, "wb").write(raw)