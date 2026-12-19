#!/bin/bash
set -e
cd /mnt/d/2/doubao/warsaw/fp_out_win
mkdir -p bak
[ -f bak/storedownloadd_ios.bundle.orig ] || cp storedownloadd_ios.bundle bak/storedownloadd_ios.bundle.orig
[ -f bak/AMPLibraryAgent_ios.bundle.orig ] || cp AMPLibraryAgent_ios.bundle bak/AMPLibraryAgent_ios.bundle.orig
cp bak/storedownloadd_ios.bundle.orig storedownloadd_ios.bundle
cp bak/AMPLibraryAgent_ios.bundle.orig AMPLibraryAgent_ios.bundle
python3 patch_add_dylib.py storedownloadd_ios.bundle /tmp/fp_test/libfix.dylib __kCFURLWriterBundleIdentifierKey _AuthorizationCopyRights _AuthorizationCreate _AuthorizationFree
python3 patch_add_dylib.py AMPLibraryAgent_ios.bundle /tmp/fp_test/libfix.dylib '_syslog$DARWIN_EXTSN'
/root/fpwork/ldid_linux -S storedownloadd_ios.bundle
/root/fpwork/ldid_linux -S AMPLibraryAgent_ios.bundle
ls -la storedownloadd_ios.bundle AMPLibraryAgent_ios.bundle
sha256sum bak/storedownloadd_ios.bundle.orig storedownloadd_ios.bundle bak/AMPLibraryAgent_ios.bundle.orig AMPLibraryAgent_ios.bundle