# warsaw-port-ci

CI-driven build for the HackiOS M1 "lightup" milestone on the REDMI K100
(codename **warsaw**, SM8750, `qcom,sun`; DT root model "Qualcomm Technologies,
Inc. Warsaw based on SM8750"): build the Mu-Silicium UEFI, the XNU loader and
assemble `loader-shell-warsaw.img` for `fastboot boot` (no partition writes).

## Based on

This repository contains only warsaw-specific patches, scripts and the GitHub
Actions workflow. **All build sources come from the upstream projects by
[iola1999](https://github.com/iola1999)** — this repo does not fork them, the
workflow checks out the upstream branches on every run and applies the patch
tree in [`patches/`](patches/) on top:

- [iola1999/hackios-mu-silicium](https://github.com/iola1999/hackios-mu-silicium)
  (branch `k90-port`) — Mu/EDK2 UEFI. The [`patches/Platforms/Xiaomi/warsawPkg/`](patches/Platforms/Xiaomi/warsawPkg/)
  tree is derived from that branch's `annibalePkg/` (REDMI K90, same SM8750 SoC):
  global `annibale`→`warsaw` rename in the dsc/fdf/dec/DeviceBuild.py, warsaw
  framebuffer 1280×2772, and the warsaw panel XML; the prebuilt-driver
  references (`Binaries/annibale` = `dodge`) are kept as upstream intends.
- [iola1999/hackios-xnu-kernel](https://github.com/iola1999/hackios-xnu-kernel)
  (branch `k90-port`) — the XNU loader (`xnuloader/build.sh`), payload packing
  (`mkpayload.py`) and image assembly (`mkxnuimg.py`) are used unmodified.
- [iola1999/hackios-redmi-k90-annibale](https://github.com/iola1999/hackios-redmi-k90-annibale)
  — schema reference for the generated panel XML (`tools/dts2panelxml.py`).

## Files

- `patches/` — cp-overwrite patch tree (mu-silicium repo-relative paths), see `patches-manifest.txt` (sha256+size of every file)
- `panel/warsaw-p12x.xml` — generated Mu-Silicium panel XML for the warsaw P12X DSC cmd panel
- `panel/warsaw_dtbo_0.dtb` — device-tree overlay extracted from the warsaw phone (used with `fdtoverlay` for an experimental DTB merge; the real vendor_boot base DT is still pending)
- `scripts/` — `apply-patches.sh`, `gen-panel-xml.mjs`
- `.github/workflows/build-uefi.yml` — the whole build: clone upstream → apply patches → merge DTB → UEFI → loader → payload → `loader-shell-warsaw.img` artifact

No vendor firmware or device binaries are stored here (the dtbo is a DT
overlay of the device's hardware description, needed to boot our own build).
