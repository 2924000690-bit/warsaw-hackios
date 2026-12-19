#!/usr/bin/env python3
import os
src = "/mnt/d/2/doubao/warsaw/fp_out_win/CoreFP_ios.dylib"
data = open(src, "rb").read()
CH = 15728640
n = (len(data) + CH - 1) // CH
for i in range(n):
    part = data[i * CH:(i + 1) * CH]
    with open("/mnt/d/2/doubao/warsaw/fp_out_win/CoreFP.chunk%d" % i, "wb") as f:
        f.write(part)
    print("chunk", i, len(part))
print("total", len(data), "chunks", n)