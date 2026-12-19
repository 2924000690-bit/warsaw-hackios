#!/usr/bin/env python3
import struct, sys, re
path = sys.argv[1]
kw = sys.argv[2] if len(sys.argv) > 2 else "xpc,dispatch,RunLoop,main,NSObj"
raw = open(path, "rb").read()
ncmds, sizeofcmds = struct.unpack_from("<II", raw, 16)
cf_off = 0; dylibs = []
off = 32
for _ in range(ncmds):
    cmd, cmdsize = struct.unpack_from("<II", raw, off)
    if cmd in (0x0c, 0x80000018, 0x8000001f, 0x80000023, 0x20):
        so = struct.unpack_from("<I", raw, off + 8)[0]
        dylibs.append(bytes(raw[off+so:off+cmdsize]).split(b"\x00", 1)[0].decode())
    elif cmd == 0x80000034:
        cf_off = struct.unpack_from("<I", raw, off + 8)[0]
    off += cmdsize
hdr = struct.unpack_from("<7I", raw, cf_off)
starts_off, imports_off, syms_off, imports_cnt, imports_fmt, _ = hdr[1:7]
syms = []
for i in range(imports_cnt):
    if imports_fmt == 1:
        w0 = struct.unpack_from("<I", raw, cf_off + imports_off + i * 4)[0]
    else:
        w0 = struct.unpack_from("<I", raw, cf_off + imports_off + i * 8)[0]
    lo = w0 & 0xff; no = (w0 >> 9) & 0x7fffff
    end = raw.find(b"\x00", cf_off + syms_off + no)
    nm = bytes(raw[cf_off + syms_off + no:end]).decode()
    syms.append((i, lo, nm))
kws = kw.split(",")
for i, lo, nm in syms:
    if any(k.lower() in nm.lower() for k in kws):
        lib = dylibs[lo-1] if 0 < lo <= len(dylibs) else hex(lo)
        print(i, lo, nm, "  <-", lib)
print("total imports", len(syms), "dylibs", len(dylibs))