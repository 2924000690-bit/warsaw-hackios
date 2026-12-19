#!/usr/bin/env python3
import struct, sys
p = sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/2/doubao/warsaw/fp_out_win/fairplayd_ios_bypass.bundle'
ba = open(p, 'rb').read()
magic, cputype, cpusubtype, _, ncmds, sizeofcmds, flags, reserved = struct.unpack_from("<IIIIIIII", ba, 0)
off = 32
segs = []
for _ in range(ncmds):
    cmd, cmdsize = struct.unpack_from("<II", ba, off)
    if cmd == 0x19:
        nm = bytes(ba[off + 8:off + 24]).split(b"\x00", 1)[0].decode()
        vm, vsz, fo, fsz, m, pr = struct.unpack_from("<QQQQII", ba, off + 24)
        segs.append((nm, vm, vsz, fo, fsz, pr))
        print("SEG %-16s vm=0x%x vsz=0x%x fo=0x%x fsz=0x%x prot=%d" % (nm, vm, vsz, fo, fsz, pr & 7))
    off += cmdsize
print("ncmds", ncmds)
if len(sys.argv) > 2:
    o = int(sys.argv[2], 16)
    print("bytes at", hex(o), ba[o:o+32].hex())