# system/ — 自己合成 warsaw 完整系统镜像（root.apfs + boot-ios.img）

Release 里的 `boot-ios-warsaw.img` 是别人做好的整包；想自己改（改注入库、改 launchd、重打 root）就按这里来。
全部输入都不是本仓库的：上游 K90 v0.3.2 发行包、Apple 的 iPhone18,3 iOS 26.6.2 IPSW、你自己手机的固件。

## 需要的东西

| 输入 | 来源 |
|---|---|
| `hackios-k90-v0.3.2/` 发行包 | iola1999/hackios-redmi-k90-annibale Releases 的 `hackios-k90-v0.3.2.tar.gz` 解压（提供 `tools/release/assemble.py`、`manifest.json`、`local-files.plist`、`root/`、`mkapfs.py`、`mkpayload.py`、`reseal-loader-img.py`） |
| `ipsw/`（`os.dmg` `systemos.dmg` `appos.dmg`，约 15 GB） | `python3 hackios-k90-v0.3.2/tools/release/assemble.py ipsw ipsw/`（自动下载并解密，需要 7zz / 7z 和 python `cryptography`） |
| `fw/`（`modem_a.img` `bluetooth_a.img` `gen80000_zap.mbn` `vpu35_4v.mbn`） | 从你自己手机（Android 或 fastboot dump）的 `modem_a` / `bluetooth_a` 分区、`/odm/firmware/gen80000_zap.mbn`、`/odm/firmware/vpu35_4v.mbn` 取 |
| `system/prebuilt/` | 本仓库自带：warsaw 相机 tab/isp、`libannibale-media.warsaw.dylib`、Apple ID 用户态（redwood26 / anisetted 等） |
| 内核 `kernel` | Release 的 `kernel-warsaw-drivers-v3.bin`（或 CI `build-kernel-macos` 产物） |
| 参考镜像 `REFERENCE.img` | CI `build-uefi` 产物 `loader-shell-warsaw.img`（或 Release 的 `boot-ios-warsaw.img`——只要 shim+FD+DTB 一致的 warsaw boot 镜像） |
| `loader.efi` / `rdimage` (flashboot.apfs) | `loader.efi` 用上游 `hackios-k90-v0.3.2/hackios-xnu-kernel/xnuloader/loader-phone.efi`（或用 CI/本仓库补丁自编的 loader）；`rdimage` 用 `hackios-k90-v0.3.2/payload/flashboot.apfs` |

## 1) 生成 root 系统盘

```sh
python3 system/rebuild_root.py \
  --release hackios-k90-v0.3.2 --ipsw ipsw --fw fw \
  --prebuilt system/prebuilt --out root-warsaw.apfs
```

做的事 = 上游 `assemble.py build` 的 staging（`manifest.json` 的 root 清单 + `local-files.plist` 配方，从 IPSW 和你的手机固件生成逐机文件）+ warsaw 增量（4 个相机文件进 `fw/`、替换 `lib/libannibale-media.dylib`、放 Apple ID 用户态二进制、两个 LaunchDaemon、`etc/inject.conf` 加 `libredwood26_store.dylib` 注入行）+ `mkapfs.py -z --plain fw` 打包。
要改系统盘内容（例如换 `libredwood26_store.dylib`、改注入名单、改 LaunchDaemon）就改 `rebuild_root.py` 后重跑。

## 2) 打 payload（XNUP 容器）

```sh
CL="$(cat system/cmdline.txt)"   # warsaw cmdline；不含 wifi_mac。要 Wi-Fi 用本机地址时在后面加 " wifi_mac=<你的>"
SZ=$(stat -c %s root-warsaw.apfs)
python3 hackios-k90-v0.3.2/hackios-xnu-kernel/xnuloader/mkpayload.py -o payload.bin \
  loader.efi=$PWD/loader-phone.efi kernel=$PWD/kernel-warsaw-drivers-v3.bin \
  rdimage=$PWD/flashboot.apfs --ramdisk-file boot_b:${SZ}:50331648 \
  --cmdline "$CL" --identity v57 --memsize 340000000
```

（`--ramdisk-file boot_b:<root 大小>:<偏移>`：root 系统盘内嵌在 boot_b 分区的 48 MiB = `50331648` 字节处。）

## 3) 封成 96 MiB boot 镜像（带 AVB 页脚）

```sh
python3 hackios-k90-v0.3.2/hackios-xnu-kernel/tools/reseal-loader-img.py \
  REFERENCE.img payload.bin -o boot-ios.img
```

`reseal-loader-img.py` 原样保留参考镜像的 BootShim + UEFI FD + DTB，用新 payload 重打 gzip 内核并加 AVB 页脚。
做完 `fastboot -s <序列号> flash boot_b boot-ios.img`。

## cmdline.txt 里的 warsaw 专属值

`pcie_bdf=bd_p12x.elf`（warsaw 的 PCIe BDF，K90 是 `bd_p11.elf`）、`fbwidth=1206 fbheight=2622 fbpitch=460`、
`cam=5 torch=1`、`modem=3 … ipa_data=1 bb_sim_activation=1` 等；完整一行见 `system/cmdline.txt`。