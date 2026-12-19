#!/usr/bin/env python3
import struct, sys
data = open('/mnt/c/platform-tools/trace.bin', 'rb').read()
n = len(data) // 8
pcs = struct.unpack('<%dQ' % n, data)
base = 0x103104000
SIZE = 16961328
offs = [p - base for p in pcs]
inr = [o for o in offs if 0 <= o < SIZE]
print("total", len(offs), "inrange", len(inr))
seq = []
for o in inr:
    if seq and seq[-1][0] == o: seq[-1][1] += 1
    else: seq.append([o, 1])
print("runs", len(seq), "unique", len(set(inr)))
mode = sys.argv[1] if len(sys.argv) > 1 else 'seq'
if mode == 'seq':
    lim = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    for i, (o, c) in enumerate(seq[:lim]):
        print(i, hex(o), c)
elif mode == 'hist':
    from collections import Counter
    c = Counter(inr)
    for o, k in c.most_common(80):
        print(hex(o), k)
elif mode == 'from':
    addr = int(sys.argv[2], 16)
    started = False
    cnt = 0
    for i, (o, c) in enumerate(seq):
        if not started and o == addr: started = True
        if started:
            print(i, hex(o), c)
            cnt += 1
            if cnt > 250: break