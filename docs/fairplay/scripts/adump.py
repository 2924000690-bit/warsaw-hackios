#!/usr/bin/env python3
import capstone, sys
path = sys.argv[1]
a = int(sys.argv[2], 16); b = int(sys.argv[3], 16)
d = open(path, "rb").read()
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
va = a
n = 0
while va < b and n < 400:
    got = False
    for ins in md.disasm(d[va-0x100000000:va-0x100000000+4], va):
        print("%x:\t%s\t%s" % (ins.address, ins.mnemonic, ins.op_str))
        va += ins.size
        n += 1
        got = True
        break
    if not got:
        print("%x:\t.word\t%08x" % (va, int.from_bytes(d[va-0x100000000:va-0x100000000+4], "little")))
        va += 4
        n += 1