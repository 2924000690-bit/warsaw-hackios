#!/usr/bin/env python3
"""Patch a Mach-O (chained-fixups, 64-bit) bundle: append an LC_LOAD_DYLIB for a helper dylib
and rebind selected imported symbols (by name) to that library ordinal."""
import struct, sys, os

DYLIB_CMDS = (0x0c, 0x80000018, 0x8000001f, 0x80000023, 0x20)

def parse(raw):
    ncmds, sizeofcmds = struct.unpack_from("<II", raw, 16)
    dylibs = []
    cf_off = 0
    first_sec_off = None
    off = 32
    segs = []
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", raw, off)
        if cmd in DYLIB_CMDS:
            so = struct.unpack_from("<I", raw, off + 8)[0]
            dylibs.append(bytes(raw[off + so: off + cmdsize]).split(b"\x00", 1)[0].decode())
        elif cmd == 0x80000034:
            cf_off = struct.unpack_from("<I", raw, off + 8)[0]
        elif cmd == 0x19:  # LC_SEGMENT_64
            nsects = struct.unpack_from("<I", raw, off + 64)[0]
            so = off + 72
            for _s in range(nsects):
                s_off = struct.unpack_from("<I", raw, so + 48)[0]
                s_size = struct.unpack_from("<Q", raw, so + 40)[0]
                if s_off > 0 and s_size > 0:
                    if first_sec_off is None or s_off < first_sec_off:
                        first_sec_off = s_off
                so += 80
        off += cmdsize
    return ncmds, sizeofcmds, dylibs, cf_off, first_sec_off

def imports(raw, cf_off):
    hdr = struct.unpack_from("<7I", raw, cf_off)
    starts_off, imports_off, syms_off, imports_cnt, imports_fmt, _ = hdr[1:7]
    out = []
    for i in range(imports_cnt):
        if imports_fmt == 1:
            w0 = struct.unpack_from("<I", raw, cf_off + imports_off + i * 4)[0]
        else:
            w0, _a = struct.unpack_from("<Ii", raw, cf_off + imports_off + i * 8)
        lib_ord = w0 & 0xff
        name_off = (w0 >> 9) & 0x7fffff
        end = raw.find(b"\x00", cf_off + syms_off + name_off)
        nm = bytes(raw[cf_off + syms_off + name_off:end]).decode()
        out.append((i, lib_ord, nm))
    return imports_fmt, out

def main():
    bundle, dylib_path = sys.argv[1], sys.argv[2]
    syms = sys.argv[3:]
    raw = bytearray(open(bundle, "rb").read())
    ncmds, sizeofcmds, dylibs, cf_off, first_sec = parse(raw)
    nd = len(dylibs)
    print("ncmds", ncmds, "sizeofcmds", hex(sizeofcmds), "dylibs", nd, "cf_off", hex(cf_off), "first_sec_off", hex(first_sec))
    slack = first_sec - (32 + sizeofcmds)
    print("header slack bytes:", slack)
    fmt, imp = imports(raw, cf_off)
    idx_by_name = {}
    for i, lo, nm in imp:
        idx_by_name.setdefault(nm, []).append((i, lo))
    ok = True
    for s in syms:
        if s not in idx_by_name:
            print("NOT IMPORTED:", s); ok = False
        else:
            print(s, "->", idx_by_name[s], "cur lib:", [dylibs[lo-1] if 0 < lo <= nd else lo for _, lo in idx_by_name[s]])
    if "--check" in os.environ.get("PMODE", "") or os.environ.get("PMODE") == "check":
        return
    if not ok:
        sys.exit(1)
    nb = dylib_path.encode() + b"\x00"
    cmd_size = (24 + len(nb) + 7) & ~7
    if slack < cmd_size:
        print("NOT ENOUGH SLACK: need", cmd_size, "have", slack); sys.exit(2)
    new_off = 32 + sizeofcmds
    struct.pack_into("<IIIIII", raw, new_off, 0x0c, cmd_size, 24, 0, 0x00010000, 0x00010000)
    raw[new_off + 24: new_off + 24 + len(nb)] = nb
    struct.pack_into("<II", raw, 16, ncmds + 1, sizeofcmds + cmd_size)
    new_ord = nd + 1
    hdr = struct.unpack_from("<7I", raw, cf_off)
    imports_off = hdr[2]
    patched = 0
    for i, lo, nm in imp:
        if nm in syms:
            eo = cf_off + imports_off + i * (4 if fmt == 1 else 8)
            w0 = struct.unpack_from("<I", raw, eo)[0]
            w0 = (w0 & ~0xff) | new_ord
            struct.pack_into("<I", raw, eo, w0)
            patched += 1
    open(bundle, "wb").write(raw)
    print("patched", patched, "import(s) to ordinal", new_ord, "(" + dylib_path + ")")

if __name__ == "__main__":
    main()