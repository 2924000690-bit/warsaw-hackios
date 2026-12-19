# warsaw（REDMI K90 Ultra）HackiOS 刷入教程

给想在自己机器上复现的人。**只适用于 REDMI K90 Ultra（codename warsaw，SM8750）**，
别的机型不要刷。刷机有风险（变砖 / 丢数据），后果自负。

原则只有一条：**只写 `boot_b`，不碰 `boot_a`**。Android 原样留在 `boot_a`，随时能切回去。

## 0. 准备

- 一台装了 `platform-tools`（`adb`、`fastboot`）的电脑（Windows / Linux / macOS 都行）
- 手机已解锁 Bootloader（BL）
- 一根能传数据的线，电量 ≥ 50%
- 镜像（二选一）：
  1. **推荐**：在 [Releases](../../releases) 下载 `boot-ios-warsaw.img`（96 MiB 整分区镜像：loader +
     kernel v8 + 启动卷 + 内嵌 root 系统盘，cmdline 不含 Wi-Fi MAC），核对 `.sha256` 后直接刷；
  2. 自己构建：**Actions → build-uefi → Run workflow**，`kernel_run_id` 填最近一次成功的
     **build-kernel-macos** 运行的 run id；跑完后下载 artifact **loader-shell-warsaw**，
     解压得到 `loader-shell-warsaw.img`（沿用 K90 的 `flashboot.apfs` 启动卷、**不含 root 系统盘**，
     只适合开发验证）。
  想自己合成完整镜像（改系统盘 / 加回 `wifi_mac=` / 换内核）：见 [`../system/`](../system/)。
- 先确认电脑能识别设备：`fastboot devices` 有输出（见下一步怎么进 fastboot）。

下文命令用 `-s <序列号>` 指定设备；电脑只连了一台手机时可以去掉。

## 1. 进 fastboot

### 情况 A：手机现在是 Android，或已关机
关机状态下按住 **音量下 + 电源** 开机，进入原生 LK fastboot。
`fastboot devices` 会看到一个 8 位十六进制序列号（这台机器是 `c950b12e`，你的可能不同）。

### 情况 B：手机停在 HackiOS 的 UEFI（屏幕显示 “REDMI K100 - Select Boot System” 或 “USB Fastboot - warsaw”）
UEFI 自带的 fastboot 序列号固定是 `xnuloader`，要先用它跳回原生 LK fastboot：

```
fastboot -s xnuloader reboot-bootloader
```

等约 8 秒，设备重启进原生 LK fastboot，序列号变成 8 位十六进制（本机是 `c950b12e`）。
再用 `fastboot devices` 确认。

## 2. 刷入 boot_b

```
fastboot -s c950b12e flash boot_b boot-ios-warsaw.img
```

成功会显示 `Sending 'boot_b' ... OKAY` / `Writing 'boot_b' ... OKAY` / `Finished`。
**不要刷 `boot_a`，也不要用 `fastboot flash boot`。**

## 3. 重启进 HackiOS

```
fastboot -s c950b12e reboot
```

等约 40–45 秒（首次启动更久）：屏幕出现 `REDMI K100 - Select Boot System` 菜单，随后进
HackiOS 用户态。

## 4. 回 Android

`boot_a` 没动过。重启进 fastboot（情况 A）后切回 a 槽再重启：

```
fastboot -s c950b12e set_active a
fastboot -s c950b12e reboot
```

（`set_active` 是标准 fastboot 命令，部分 LK 版本可能不支持；不支持的话在引导菜单里选
Android。）

## 常见问题

| 现象 | 原因 / 处理 |
|---|---|
| 菜单出现但进不了系统 | 刷的是不带内核的 M1 镜像 → 用带 `kernel_run_id` 的 build-uefi 重新出镜像 |
| `fastboot devices` 没输出 | 换线 / 换 USB 口（优先主板后置 2.0 口）；重新进 fastboot；Windows 上装好 fastboot 驱动 |
| `-s xnuloader reboot-bootloader` 后序列号没变 | 多等几秒；仍不变就拔线、长按电源重启，再按情况 A 进 |
| `flash boot_b` 报 `FAILED (remote: ...)` | 确认 BL 已解锁；确认 `-s` 后的序列号是当前 `fastboot devices` 显示的 |
| 想恢复原样 | 把官方固件里的 `boot.img` 刷回 `boot_b`，或 `set_active a` 回 Android |

## 已知限制（刷前先看）

- **可以**：开机进 HackiOS，App Store 登录、下载、安装 App。
- **不可以**：启动从 App Store 下载的加密 App（`cryptid=1`）——一点开就闪退，设备端没有
  FairPlay 解密链路，调试已停止，详见 [`docs/fairplay/`](../fairplay/)。
- App Store 登录需要 PC 侧配套服务（`sapd-oracle` 等），不在本仓库内，单刷镜像不能登录。
- 音频 / 摄像头 / 手电等：内核补丁已打，用户态表现未逐一验收。