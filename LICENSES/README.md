# Licenses and attribution

This repository contains only warsaw-specific patches, scripts, panel XML and
device-tree files. All build sources are pulled from the upstream projects at build
time (see the "Based on" section of the top-level README); no upstream code or release
artifacts are stored here.

The files in this directory are the verbatim licenses of the upstream projects this
repository derives from:

| File | Applies to | License |
|---|---|---|
| `hackios-redmi-k90-annibale.LICENSE` | `patches/Platforms/Xiaomi/warsawPkg/` — derived from that project's `annibalePkg/` (REDMI K90, same SM8750 SoC) | MIT |
| `hackios-mu-silicium.LICENSE` | patches applied onto [iola1999/hackios-mu-silicium](https://github.com/iola1999/hackios-mu-silicium) (branch `k90-port`) | BSD-2-Clause |
| `hackios-xnu-kernel.LICENSE` | `patches-xk/` — modifications to the XNU 12377 kernel tree; the upstream [iola1999/hackios-xnu-kernel](https://github.com/iola1999/hackios-xnu-kernel) is published under APSL 2.0 and these patches follow it | APSL 2.0 |
| `hackios-xnu-kernel.NOTICES.md` | third-party notices of the kernel (ath12k, FreeBSD LinuxKPI) | — |
| `hackios-xnu-userland.LICENSE` | the userland bring-up methodology this port follows | MIT |

The boot image produced by the CI downloads upstream release artifacts at build time
(e.g. the K90 `flashboot.apfs` boot volume) and keeps none of them in this repository.

`panel/warsaw_base.dtb` and `panel/warsaw_dtbo_0.dtb` are device-tree binaries extracted
from the warsaw phone's own `vendor_boot` / `dtbo` partitions: a hardware description
required to boot our own build, not redistributable vendor software.
