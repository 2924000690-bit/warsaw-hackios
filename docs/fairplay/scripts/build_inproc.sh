#!/bin/bash
set -e
cd /mnt/d/2/doubao/warsaw/fp_out_win
python3 mk_inproc3.py
SDK=/root/sdk17/iphoneos-sdk17.5-main/iPhoneOS17.5.sdk
clang-20 -target arm64e-apple-ios17.0 -isysroot "$SDK" -dynamiclib -Os -fuse-ld=lld -Wl,-adhoc_codesign -Wl,-undefined,dynamic_lookup -install_name /tmp/fp_test/libinproc_fpd.dylib -framework CoreFoundation -framework IOKit -o libinproc_fpd_log.dylib /root/fpwork2/libinproc_log.c
ls -la libinproc_fpd_log.dylib libinproc_fpd.dylib