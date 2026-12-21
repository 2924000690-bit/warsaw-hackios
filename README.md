# warsaw-hackios

REDMI K90 Ultra（codename **warsaw**，SM8750 / `qcom,sun`，DT model “Qualcomm Technologies,
Inc. Warsaw based on SM8750”）上的 **HackiOS**（iOS 26.6.2 / 23G90）移植工程。

本仓库只放 warsaw 专属的**补丁、脚本、CI workflow 和文档**，不 fork 上游源码：所有构建源码在
CI 里从 [iola1999](https://github.com/iola1999) 的 `k90-port` 分支现拉、现打补丁，再编出
UEFI、XNU 内核、loader 和启动镜像。

> 引导器菜单里那行 “REDMI K100 - Select Boot System” 是早期沿用的叫法，指的就是这台 warsaw。

## 现状

| 部分 | 状态 |
|---|---|
| UEFI（Mu-Silicium `warsawPkg`，1280×2772） | 可用：loader 菜单 + USB Fastboot |
| XNU 12377 内核（kernel v8） | 可用：`patches-xnu/` 三组 warsaw 驱动补丁 + ath12k Wi-Fi（lx 内存池 36 MB） |
| 启动卷 | 暂借上游 K90 release 的 `flashboot.apfs`（4 MiB，见 `build-uefi.yml`） |
| App Store 登录 / 下载 / 安装 | 可用（登录依赖 PC 侧 `sapd-oracle` 等外部组件，不在本仓库） |
| App Store **加密 App（cryptid=1）启动** | ❌ 闪退：设备端没有 FairPlay 解密链路。调试到此为止，资料存档在 [`docs/fairplay/`](docs/fairplay/) |
| 音频 / 摄像头 / 手电 / DisplayAttributes | 内核补丁已并入 `patches-xnu/`（用户态表现未逐一验收） |

完整刷入教程见 **[docs/FLASHING.md](docs/FLASHING.md)**：从装 `platform-tools`、进 fastboot、校验 sha256、
只刷 `boot_b`、切槽到回 Android、CI 构建、救砖排查都有逐步说明。**只刷 `boot_b`，`boot_a` 上的 Android 不动。**

## 下载（Release）

**[v0.1.0](https://github.com/2924000690-bit/warsaw-hackios/releases/tag/v0.1.0)**

- `boot-ios-warsaw.img` — 96 MiB 完整引导镜像（Android boot 格式 + AVB 页脚），直接刷 `boot_b`：
  loader + XNU 12377 kernel v8 + 启动卷 + 48 MiB 偏移处内嵌的 root 系统盘（Apple ID 用户态 debug 版）。
  cmdline 已去掉制作机的 Wi-Fi 出厂 MAC，任何 warsaw 都能刷
- `kernel-warsaw-drivers-v3.bin` — XNU 12377 内核 kernel v8 单独一份
- `*.sha256` — 校验文件

要自己改/重做系统盘（改注入库、launchd、加回 `wifi_mac=` 等）：见 [`system/`](system/) —— 用上游
K90 v0.3.2 release 的 assemble 工具链 + iOS 26.6.2 IPSW + 自己手机的固件在本地合成 `root.apfs`，
再 `mkpayload.py` + `reseal-loader-img.py` 封成 boot 镜像。

## 仓库结构

```
.github/workflows/
  build-kernel-macos.yml    XNU 12377 内核：k90-port@4c88b015 + patches-xnu/ 三个补丁 + LX_RINGS_MB 36
                            → artifact `xnu-12377-kernel`，并推一份到 kernel-artifact 分支
  build-uefi.yml            UEFI + xnuloader + payload → `loader-shell-warsaw.img`
                            （push 自动跑 = M1 菜单镜像；填 kernel_run_id = M2，把内核打进 payload）
  build-userland-macos.yml  arm64e 注入库/守护程序/测试程序（iOS 26 SDK，回传 userland-obj.tgz）
  build-appleid-macos.yml   Apple ID 用户态（redwood_anisetted / libannibale-store26.dylib / redwood_bio_ctl）
patches/                    mu-silicium 的 cp-overwrite 补丁树（Platforms/Xiaomi/warsawPkg + Resources/Configs/warsaw.toml）
patches-manifest.txt        patches/ 每个文件的 sha256（apply-patches.sh 用来校验）
patches-xk/                 xnuloader 补丁（loader_06a_screen_ui.inc：界面里的 warsaw / REDMI K100 字符串）
patches-xnu/                XNU 内核补丁（*.patch.gz.b64 = base64(gzip(git diff))）：
                              warsaw-audio-camera-drivers  音频功放 + 摄像头驱动 + camsensor 配置
                              warsaw-cam-power             摄像头供电轨（ldom6 AVDD / ldob9 VAF）
                              warsaw-display-attributes    MiniIOMobileFramebuffer DisplayAttributes
panel/                      warsaw 设备树（vendor_boot 的 base dtb + dtbo_a 的 overlay）和面板 XML（P12X DSC cmd）
scripts/
  apply-patches.sh          把 patches/ 拷进 mu-silicium 检出并按 manifest 校验
  gen-panel-xml.mjs         从 dtb 生成 Mu-Silicium 面板 XML（参考 annibale 的 dts2panelxml.py）
docs/
  FLASHING.md               刷入教程（给别人看的）
  fairplay/                 FairPlay 离线解密调试存档：结论、脚本、设备日志、采样轨迹
LICENSES/                   上游许可证原文与归属说明
```

## 构建（GitHub Actions）

所有 workflow 都只支持手动触发：**Actions → 选 workflow → Run workflow**。

1. **build-kernel-macos**（macos-26 + Xcode 26.5，约几十分钟）
   编出 `xnu-12377-kernel` artifact（`mach.development.bcm2837`），同时把同一份二进制推到
   `kernel-artifact` 分支的 `kernel-warsaw-drivers-v3.bin`。
2. **build-uefi**（ubuntu-24.04）
   - `kernel_run_id` 留空：只出 M1 菜单镜像（push 到 `main` 时也会自动跑这个）。
   - `kernel_run_id` 填第 1 步的 run id：下载该次运行的内核并打进 payload，得到完整的
     `loader-shell-warsaw.img`（artifact `loader-shell-warsaw`）。
   - 镜像内容：BootShim + Mu-Silicium UEFI（`warsawPkg`，DTB 由 `panel/` 用 `fdtoverlay` 合并）+
     xnuloader + payload（内核 + 启动卷 `flashboot.apfs`），cmdline 见 `WARSAW_CMDLINE`。
3. **build-userland-macos** / **build-appleid-macos**（macos-26）
   编 arm64e 用户态产物，分别上传 `userland-obj` artifact / 推 `appleid-artifact` 分支。
   `build-appleid-macos` 取上游 [GIT-LINCC/nx789j-hakios-ios26](https://github.com/GIT-LINCC/nx789j-hakios-ios26)
   的几个源文件 + apple-auth + mbedtls 编译，**目前尚无成功产物**（最近一次运行未通过）。

## 上游与许可

构建时拉取的上游仓：

- [iola1999/hackios-mu-silicium](https://github.com/iola1999/hackios-mu-silicium)（`k90-port`）— Mu/EDK2 UEFI；`patches/Platforms/Xiaomi/warsawPkg/` 派生自其 `annibalePkg/`
- [iola1999/hackios-xnu-kernel](https://github.com/iola1999/hackios-xnu-kernel)（`k90-port`）— XNU 内核 + xnuloader；`patches-xnu/` 在其 commit `4c88b015` 上打
- [iola1999/hackios-xnu-userland](https://github.com/iola1999/hackios-xnu-userland)（`k90-port`）— 用户态注入库/守护程序
- [iola1999/hackios-redmi-k90-annibale](https://github.com/iola1999/hackios-redmi-k90-annibale)（`v0.2.8`）— 面板 XML schema 参考；`flashboot.apfs` 启动卷（构建时下载，不入库）
- [GIT-LINCC/nx789j-hakios-ios26](https://github.com/GIT-LINCC/nx789j-hakios-ios26)、apple-auth、mbedtls — `build-appleid-macos` 与 FairPlay 调研的参照

许可证与归属见 [`LICENSES/`](LICENSES/)。仓库里不含厂商固件；`panel/*.dtb` 是从本机
`vendor_boot` / `dtbo` 分区提取的硬件描述（boot 自己的构建所必需）。

## 历史

2026-12-16 建的临时公开仓库 **warsaw-kernel-ci**（内核 / 驱动补丁 / Apple ID 的 CI 镜像）
已并入本仓库（`patches-xnu/`、`build-kernel-macos.yml`、`build-appleid-macos.yml`）并删除；
它 `kernel-artifact` 分支里旧的 `kernel-36u.*`、`kernel-warsaw-drivers-v2/v3.bin` 已原样迁到本仓库的
`kernel-artifact` 分支。现在内核/驱动/系统盘的构建与产物都只在本仓库。

## 赞赏

如果这个项目对你有帮助，欢迎扫码赞赏支持（完全自愿）：

<img src="docs/wechat-reward.png" alt="微信赞赏码" width="260">
