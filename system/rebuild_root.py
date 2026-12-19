#!/usr/bin/env python3
"""Build the warsaw root.apfs (system volume) from public inputs + your own phone.

This is the warsaw variant of tools/release/assemble.py from the upstream
iola1999/hackios-redmi-k90-annibale v0.3.2 release. It stages the root tree from the K90
release (`manifest.json` entries + `root/` skeleton), regenerates the per-phone files
with the release's own recipes (local-files.plist) out of the iPhone18,3 iOS 26.6.2 IPSW
and your warsaw phone's firmware dumps, then adds the warsaw-only pieces from
`prebuilt/` and packs the APFS image with the release's mkapfs.py.

usage:
  rebuild_root.py --release DIR --ipsw DIR --fw DIR [--out FILE] [--prebuilt DIR]

  --release   unpacked hackios-k90-v0.3.2 release tree (has tools/release/assemble.py,
              manifest.json, local-files.plist, root/ and hackios-xnu-userland/)
  --ipsw      directory holding os.dmg, systemos.dmg, appos.dmg
              (produced by: python3 tools/release/assemble.py ipsw <dir>)
  --fw        directory holding your phone's modem_a.img, bluetooth_a.img,
              gen80000_zap.mbn, vpu35_4v.mbn (see docs/SYSTEM-IMAGE.md)
  --prebuilt  system/prebuilt/ from this repository (default: next to this script)
  --out       output image (default: ./root-warsaw.apfs)
"""
import argparse
import hashlib
import json
import os
import plistlib
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

CAMERA_PREBUILT = {
    "camera-ov20b-front-mode4.tab": "c94fbaf72485bf8ae0276283809fc10c98d671c7331084b1fed5325701d4168b",
    "camera-ov20b40.isp": "66ac35c3efb267fb14640f9b7b389fc5c15ce45678f9072f06c389d462f1c588",
    "camera-ovx8000-wide-mode24.tab": "8828611191dd651bbf23f902c5c408eed59d44482f074a9fd496bba370bbcdc1",
    "camera-ovx8000.isp": "446417e3f703efa594423659ddf17e7371d95673245bf809af4f54e7530a2b6a",
}
MEDIA_DYLIB = "libannibale-media.warsaw.dylib"
MEDIA_DYLIB_SHA = "3ff723f0b09e852a820beb9bee31b7fed0a3e7cb45b4e94f9a8f4257ba431a52"
APPLEID_PREBUILT = {
    "bin/redwood_anisetted": "5f26a6b64e24a8c1d0440d3c3a5c668cba270559af54e92da2bf17a017d38745",
    "bin/ldid": "ac382abc96d4d778b6d7ad19d0a06c19f7e177b663c3f34271722feff59d7e9a",
    "bin/redwood_fpdec": "87ba1096877b50dc83b71ec770737b0d24bc67dc99fab2af076ab815c4e0b0cf",
    "bin/redwood_bio_ctl": "8dda2a0f471ecf69398d2b8a2ecb555b224e3c4f92ea7252929fcdc811711f78",
    "bin/strscan": "27cc8104699a0a15305fd04313d1739995ebe6fad8f6a1fbabd747a2947f72ff",
    "lib/libredwood26_store.dylib": "e163e8fe2ed4c128dacc759dbaaff738799637ae1d1a1947d1c339cf252e8ffd",
}


def check_sha(path, want):
    got = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if got != want:
        raise SystemExit(f"{path}: sha256 {got}, expected {want}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--release", type=Path, required=True)
    ap.add_argument("--ipsw", type=Path, required=True)
    ap.add_argument("--fw", type=Path, required=True)
    ap.add_argument("--prebuilt", type=Path, default=HERE / "prebuilt")
    ap.add_argument("--out", type=Path, default=Path("root-warsaw.apfs"))
    args = ap.parse_args()

    rel, prebuilt, out_img = args.release.resolve(), args.prebuilt.resolve(), args.out.resolve()
    sys.path.insert(0, str(rel / "tools/release"))
    import assemble  # noqa: E402
    import localfiles  # noqa: E402

    manifest = json.loads((rel / "manifest.json").read_text())
    recipes = plistlib.loads((rel / "local-files.plist").read_bytes())["files"]
    if any(r.get("kind", "").startswith("camera") for r in recipes):
        raise SystemExit("local-files.plist unexpectedly already has camera recipes")

    class Args:
        pass

    fw_args = Args()
    fw_args.modem = args.fw / "modem_a.img"
    fw_args.bluetooth = args.fw / "bluetooth_a.img"
    fw_args.zap = args.fw / "gen80000_zap.mbn"
    fw_args.iris = args.fw / "vpu35_4v.mbn"
    fw_args.camera = None
    for path in (fw_args.modem, fw_args.bluetooth, fw_args.zap, fw_args.iris):
        if not path.is_file():
            raise SystemExit(f"{path}: not found")

    with tempfile.TemporaryDirectory(prefix="warsaw-root-") as tmp:
        work = Path(tmp)
        seven = assemble.seven_zip()
        print("reading iOS files from IPSW dmgs...", flush=True)
        ios = assemble.extract_ios(seven, args.ipsw, {r["from"] for r in recipes if "from" in r}, work)
        print("reading var skeleton...", flush=True)
        skeleton = assemble.var_skeleton(seven, args.ipsw, work)
        print("extracting phone firmware...", flush=True)
        fw = assemble.firmware(fw_args, recipes, work)

        print("staging root tree...", flush=True)
        staging = work / "root"
        staging.mkdir()
        by_path = {r["path"]: r for r in recipes}
        for relpath, kind, mode, target in manifest["root"]["entries"]:
            dest = staging / relpath
            if kind == "dir":
                dest.mkdir()
            elif kind == "link":
                os.symlink(target, dest)
            elif relpath not in by_path:
                shutil.copyfile(rel / "root" / relpath, dest)

        jobs_dir = staging / "LaunchDaemons"
        patch_cc = (
            assemble.commcenter_patcher()
            if any(r["kind"] == "commcenter" for r in recipes)
            else None
        )
        order = sorted(recipes, key=lambda r: r["kind"] == "cache")
        for r in order:
            jobs = {p.name: p.read_bytes() for p in jobs_dir.glob("*.plist")} if r["kind"] == "cache" else {}
            data = localfiles.make(
                r,
                lambda ref: ios[ref].read_bytes(),
                skeleton,
                jobs,
                lambda name: fw[name],
                patch_cc,
            )
            (staging / r["path"]).write_bytes(data)
        for relpath, kind, mode, _ in reversed(manifest["root"]["entries"]):
            if kind != "link":
                os.chmod(staging / relpath, mode)

        # ---- warsaw camera firmware (prebuilt .tab/.isp for the warsw sensor set) ----
        for name, want in CAMERA_PREBUILT.items():
            src = prebuilt / "fw-camera" / name
            check_sha(src, want)
            dst = staging / "fw" / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            os.chmod(dst, 0o644)
            print(f"added fw/{name}: {dst.stat().st_size} bytes", flush=True)

        # ---- warsaw media library (patched libannibale-media) ----
        src = prebuilt / MEDIA_DYLIB
        check_sha(src, MEDIA_DYLIB_SHA)
        dst = staging / "lib/libannibale-media.dylib"
        shutil.copyfile(src, dst)
        os.chmod(dst, 0o755)
        print(f"replaced lib/libannibale-media.dylib: {dst.stat().st_size} bytes", flush=True)

        # ---- Apple ID / iCloud userland (redwood26 / anisette) ----
        for relpath, want in APPLEID_PREBUILT.items():
            src = prebuilt / "appleid" / relpath
            check_sha(src, want)
            dst = staging / relpath
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            os.chmod(dst, 0o755 if relpath.startswith(("bin/", "lib/")) else 0o644)
            print(f"added {relpath}: {dst.stat().st_size} bytes", flush=True)

        # LaunchDaemon: loopback Anisette daemon, gated by anisette_url.txt
        anisetted_pl = {
            "Label": "com.redwood.anisetted",
            "ProgramArguments": ["/annibale/bin/redwood_anisetted"],
            "RunAtLoad": False,
            "KeepAlive": {"PathState": {"/private/var/hakios_sapd/anisette_url.txt": True}},
            "EnablePressuredExit": False,
            "ExitTimeOut": 3,
            "ThrottleInterval": 1,
            "JetsamProperties": {
                "JetsamPriority": 100,
                "ActiveSoftMemoryLimit": 48,
                "InactiveHardMemoryLimit": 32,
                "JetsamMemoryLimit": 48,
            },
            "StandardOutPath": "/private/var/anisetted.log",
            "StandardErrorPath": "/private/var/anisetted.log",
            "UserName": "root",
        }
        (staging / "LaunchDaemons/com.redwood.anisetted.plist").write_bytes(
            plistlib.dumps(anisetted_pl, fmt=plistlib.FMT_XML, sort_keys=False)
        )
        # One-shot seeding job: writes /private/var/hakios_sapd/anisette_url.txt at boot.
        seed_pl = {
            "Label": "com.annibale.anisette-seed",
            "ProgramArguments": ["/annibale/bin/redwood_bio_ctl", "anisette", "local"],
            "RunAtLoad": True,
            "KeepAlive": {"SuccessfulExit": False},
            "ThrottleInterval": 5,
            "StandardOutPath": "/dev/console",
            "StandardErrorPath": "/dev/console",
        }
        (staging / "LaunchDaemons/com.annibale.anisette-seed.plist").write_bytes(
            plistlib.dumps(seed_pl, fmt=plistlib.FMT_XML, sort_keys=False)
        )
        print("added LaunchDaemons/com.redwood.anisetted.plist and com.annibale.anisette-seed.plist", flush=True)

        inject_line = (
            "/annibale/lib/libredwood26_store.dylib "
            "AppStore appstored akd accountsd appleaccountd Preferences ind familycircled cloudd cdpd "
            "bird cloudphotod photolibraryd dataaccessd calaccessd com.apple.sbd sbd "
            "ProtectedCloudKeySyncing apsd\n"
        )
        inject_path = staging / "etc/inject.conf"
        inject_txt = inject_path.read_text()
        if "libredwood26_store.dylib" in inject_txt:
            raise SystemExit("inject.conf already contains libredwood26_store.dylib")
        if not inject_txt.endswith("\n"):
            inject_txt += "\n"
        inject_txt += inject_line
        if len(inject_txt.encode()) >= 4096:
            raise SystemExit("inject.conf exceeds 4096 bytes")
        inject_path.write_text(inject_txt)
        print("updated etc/inject.conf:\n" + inject_line.rstrip(), flush=True)

        print("building APFS root image...", flush=True)
        assemble.run(
            [
                sys.executable,
                rel / "hackios-xnu-userland/tools/apfs/mkapfs.py",
                "-z",
                "--plain",
                "fw",
                "-o",
                out_img,
                f"{manifest['volume']}={staging}",
            ],
            stdout=assemble.subprocess.DEVNULL,
        )
        print(
            f"{out_img}: {out_img.stat().st_size} bytes, SHA-256 {hashlib.sha256(out_img.read_bytes()).hexdigest()}",
            flush=True,
        )


if __name__ == "__main__":
    main()