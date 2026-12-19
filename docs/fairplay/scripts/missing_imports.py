#!/usr/bin/env python3
"""List imports of a Mac arm64e bundle that are missing from the iOS SDK tbds (by lib ordinal)."""
import struct, sys, os

SDK = "/root/sdk17/iphoneos-sdk17.5-main/iPhoneOS17.5.sdk"
TBD_GUESS = {
    "/usr/lib/libSystem.B.dylib": ["usr/lib/libSystem.tbd"],
    "/usr/lib/libobjc.A.dylib": ["usr/lib/libobjc.tbd"],
    "/usr/lib/libc++.1.dylib": ["usr/lib/libc++.1.tbd"],
    "/usr/lib/libz.1.dylib": ["usr/lib/libz.1.tbd"],
    "/usr/lib/libsqlite3.dylib": ["usr/lib/libsqlite3.tbd"],
    "/System/Library/Frameworks/CoreFoundation.framework/Versions/A/CoreFoundation": ["System/Library/Frameworks/CoreFoundation.framework/CoreFoundation.tbd"],
    "/System/Library/Frameworks/Foundation.framework/Versions/C/Foundation": ["System/Library/Frameworks/Foundation.framework/Foundation.tbd"],
    "/System/Library/Frameworks/Security.framework/Versions/A/Security": ["System/Library/Frameworks/Security.framework/Security.tbd"],
    "/System/Library/Frameworks/IOKit.framework/Versions/A/IOKit": ["System/Library/Frameworks/IOKit.framework/IOKit.tbd"],
    "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation": ["System/Library/Frameworks/CoreFoundation.framework/CoreFoundation.tbd"],
    "/System/Library/Frameworks/Foundation.framework/Foundation": ["System/Library/Frameworks/Foundation.framework/Foundation.tbd"],
    "/System/Library/Frameworks/Security.framework/Security": ["System/Library/Frameworks/Security.framework/Security.tbd"],
    "/System/Library/Frameworks/IOKit.framework/IOKit": ["System/Library/Frameworks/IOKit.framework/IOKit.tbd"],
}

def analyze(path):
    raw = open(path, "rb").read()
    ncmds, sizeofcmds = struct.unpack_from("<II", raw, 16)
    dylibs = []
    cf_off = 0
    off = 32
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", raw, off)
        if cmd in (0x0c, 0x80000018, 0x8000001f, 0x80000023):
            so = struct.unpack_from("<I", raw, off + 8)[0]
            dylibs.append(bytes(raw[off + so: off + cmdsize]).split(b"\x00", 1)[0].decode())
        elif cmd == 0x80000034:
            cf_off = struct.unpack_from("<I", raw, off + 8)[0]
        off += cmdsize
    print("==", os.path.basename(path), "dylibs:", len(dylibs), "cf_off:", hex(cf_off))
    for i, d in enumerate(dylibs, 1):
        print("  ord %2d: %s" % (i, d))
    hdr = struct.unpack_from("<7I", raw, cf_off)
    starts_off, imports_off, syms_off, imports_cnt, imports_fmt, _ = hdr[1:7]
    print("  imports:", imports_cnt, "fmt", imports_fmt)
    # cache tbds
    tbdcache = {}
    def tbd_for(dylib_path):
        cands = TBD_GUESS.get(dylib_path)
        if not cands:
            return None
        for c in cands:
            p = os.path.join(SDK, c)
            if os.path.isfile(p):
                if p not in tbdcache:
                    tbdcache[p] = open(p, errors="ignore").read()
                return tbdcache[p]
        return ""
    missing = {}
    for i in range(imports_cnt):
        if imports_fmt == 1:
            w0 = struct.unpack_from("<I", raw, cf_off + imports_off + i * 4)[0]
        else:
            w0, _ = struct.unpack_from("<Ii", raw, cf_off + imports_off + i * 8)
        lib_ord = w0 & 0xff
        name_off = (w0 >> 9) & 0x7fffff
        end = raw.find(b"\x00", cf_off + syms_off + name_off)
        nm = bytes(raw[cf_off + syms_off + name_off:end]).decode()
        if lib_ord == 0 or lib_ord > len(dylibs):
            continue
        dp = dylibs[lib_ord - 1]
        if dp.startswith("@"):  # stub dylib etc
            continue
        tbd = tbd_for(dp)
        if tbd is None:
            continue
        if not tbd:
            continue
        tok_ok = any(t in tbd for t in (f" {nm},", f" {nm} ", f" {nm}\n", f"[{nm},", f"'{nm}'", f" {nm}]"))
        if not tok_ok:
            missing.setdefault(dp, []).append(nm)
    print("  MISSING:")
    for dp, syms in missing.items():
        print("   ", dp)
        for s in sorted(set(syms)):
            print("      ", s)
    return missing

if __name__ == "__main__":
    for p in sys.argv[1:]:
        analyze(p)