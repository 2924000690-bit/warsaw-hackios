#!/bin/bash
set -e
cd /mnt/d/2/doubao/warsaw/fp_out_win
SDK=/root/sdk17/iphoneos-sdk17.5-main/iPhoneOS17.5.sdk
clang-20 -target arm64e-apple-ios17.0 -isysroot "$SDK" -O2 -dynamiclib -fuse-ld=lld -Wl,-adhoc_codesign libfix.c -o libfix.dylib
clang-20 -target arm64e-apple-ios17.0 -isysroot "$SDK" -O2 -fuse-ld=lld -Wl,-adhoc_codesign fp_launch.c -o fp_launch
python3 mk_long3.py
cd /root/fpwork2
clang-20 -target arm64e-apple-ios17.0 -isysroot "$SDK" -fobjc-arc -O2 -fuse-ld=lld -Wl,-adhoc_codesign -framework Foundation e2e_long.m -o e2e_long
cp e2e_long /mnt/d/2/doubao/warsaw/fp_out_win/e2e_long
cd /mnt/d/2/doubao/warsaw/fp_out_win
ls -la libfix.dylib fp_launch e2e_long
llvm-nm-20 libfix.dylib 2>/dev/null | head -20 || true