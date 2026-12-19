#!/usr/bin/env python3
import struct, sys
data = open('/mnt/c/platform-tools/trace.bin', 'rb').read()
n = len(data) // 8
pcs = struct.unpack('<%dQ' % n, data)
base = 0x103104000
SIZE = 16961328
offs = [p - base for p in pcs]
inr = [o for o in offs if 0 <= o < SIZE]
seq = []
for o in inr:
    if seq and seq[-1][0] == o: seq[-1][1] += 1
    else: seq.append([o, 1])
marks = [0x35ffcc, 0x2ef3fc, 0xe7994, 0xbe70a4, 0xbe70e8, 0xe8d78]
for m in marks:
    idx = [i for i, (o, c) in enumerate(seq) if o == m or abs(o - m) < 0x40]
    print(hex(m), "idx", idx[:10])
# print window around e7994
if len(sys.argv) > 1:
    a = int(sys.argv[1]); b = int(sys.argv[2])
    for i in range(max(0, a), min(len(seq), b)):
        print(i, hex(seq[i][0]), seq[i][1])