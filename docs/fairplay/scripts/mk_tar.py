#!/usr/bin/env python3
"""Build the ustar archive that annsh "untar" unpacks into /tmp (fp_test/... layout)."""
import io
import os
import shutil
import tarfile
import zlib

SRC = "/mnt/d/2/doubao/warsaw/fp_out_win"
STAGE = "/tmp/fpstage"
OUT = "/mnt/d/2/doubao/warsaw/fp_out_win/fp_test.tar"

FILES = [
    ("CoreFP_ios.dylib", "fp_test/CoreFP.framework/Versions/A/CoreFP", 0o755),
    ("CoreFP.icxs", "fp_test/CoreFP.framework/Versions/A/Resources/CoreFP.icxs", 0o644),
    ("fairplayd_ios_bypass.bundle", "fp_test/fairplayd_ios_bypass.bundle", 0o755),
    ("storedownloadd_ios.bundle", "fp_test/storedownloadd_ios.bundle", 0o755),
    ("AMPLibraryAgent_ios.bundle", "fp_test/AMPLibraryAgent_ios.bundle", 0o755),
    ("libfpdstub.dylib", "fp_test/libfpdstub.dylib", 0o755),
    ("libmacstub_sd.dylib", "fp_test/libmacstub_sd.dylib", 0o755),
    ("libmacstub_amp.dylib", "fp_test/libmacstub_amp.dylib", 0o755),
    ("libinproc_fpd.dylib", "fp_test/libinproc_fpd.dylib", 0o755),
    ("e2e_arm64e_wait", "fp_test/e2e_arm64e_wait", 0o755),
]
DIRS = [
    ("fp_test", 0o755),
    ("fp_test/CoreFP.framework", 0o755),
    ("fp_test/CoreFP.framework/Versions", 0o755),
    ("fp_test/CoreFP.framework/Versions/A", 0o755),
    ("fp_test/CoreFP.framework/Versions/A/Resources", 0o755),
    ("fp_test/arm64e_enroll", 0o755),
    ("fp_test/arm64e_enroll/SC Info", 0o755),
]

if os.path.exists(STAGE):
    shutil.rmtree(STAGE)
os.makedirs(STAGE)

with tarfile.open(OUT, "w", format=tarfile.USTAR_FORMAT) as tf:
    # directories first, parents before children
    for d, mode in DIRS:
        ti = tarfile.TarInfo(d)
        ti.type = tarfile.DIRTYPE
        ti.mode = mode
        ti.uid = 0
        ti.gid = 0
        ti.mtime = 1750000000
        tf.addfile(ti)
    for src_name, arc, mode in FILES:
        p = os.path.join(SRC, src_name)
        data = open(p, "rb").read()
        ti = tarfile.TarInfo(arc)
        ti.size = len(data)
        ti.mode = mode
        ti.uid = 0
        ti.gid = 0
        ti.mtime = 1750000000
        tf.addfile(ti, io.BytesIO(data))
        print(arc, len(data))

raw = open(OUT, "rb").read()
print("TAR", OUT, len(raw), "crc32=%08x" % (zlib.crc32(raw) & 0xffffffff))
CH = 15 * 1024 * 1024
n = 0
off = 0
while off < len(raw):
    part = raw[off:off + CH]
    name = "/mnt/d/2/doubao/warsaw/fp_out_win/fp_test.tar.%d" % n
    open(name, "wb").write(part)
    print("chunk", n, "off", off, "len", len(part), name)
    off += len(part)
    n += 1