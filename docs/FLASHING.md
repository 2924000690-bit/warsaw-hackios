# warsaw（REDMI K90 Ultra）HackiOS 刷入教程

写给想在自己机器上复现的人。**只适用于 REDMI K90 Ultra（codename `warsaw`，SM8750 / `qcom,sun`）**，
别的机型（包括 K90 标准版 / K90 Pro Max）不要刷。刷机有变砖、丢数据的风险，后果自负。

原则只有一条：

> **只写 `boot_b`，不碰 `boot_a`。** Android 原样留在 `boot_a`，随时能切回去。

---

## 0. 你需要什么

### 硬件

| 项目 | 要求 |
|---|---|
| 手机 | REDMI K90 Ultra（`warsaw`），**Bootloader 已解锁**（设置 → 关于手机 → 连点 MIUI/HyperOS 版本号开开发者选项，绑定小米账号并等待解锁期，用小米解锁工具解锁） |
| 电脑 | Windows / Linux / macOS 都行，能装 `platform-tools`（`adb` + `fastboot`） |
| 数据线 | 能传数据（不是只能充电的线）；台式机优先插**主板后置 USB 口** |
| 电量 | ≥ 50%，刷机全程别拔线、别断电 |

> 解锁 Bootloader 会清空手机数据；刷 `boot_b` 本身不动 `userdata`，但为防万一先备份。

### 软件

- Android SDK Platform Tools：<https://developer.android.com/tools/releases/platform-tools>
  - 解压后把目录加入 `PATH`，或者直接在该目录里开终端；
  - 验证：`fastboot --version` 能输出版本号。
- Windows 驱动：一般装 Google USB Driver 即可；识别不到时再装小米官方驱动（见第 1 节排查）。

### 镜像文件（二选一）

**① 直接刷 Release（推荐，给大多数人）**

去 Releases 页面（[v0.1.0](../../releases/tag/v0.1.0)）下载：

| 文件 | 大小 | 说明 |
|---|---|---|
| `boot-ios-warsaw.img` | 96 MiB（100,663,296 字节） | **要刷的就是它**。是一整个 boot 分区镜像：BootShim + UEFI（含 DTB）+ xnuloader + payload（内核 v8 + 启动卷）+ 48 MiB 偏移处内嵌的 root 系统盘 + AVB 页脚 |
| `boot-ios-warsaw.img.sha256` | 85 字节 | 校验文件 |
| `kernel-warsaw-drivers-v3.bin` | 约 21 MiB | 单独的内核二进制（只有自己合成系统盘时才用得到，刷机不需要） |
| `kernel-warsaw-drivers-v3.sha256` | 95 字节 | 校验文件 |

`boot-ios-warsaw.img` 的 SHA-256：

```
1b7c6c4a0ca3b7fe4d35a8ffec99a1cc3160bfc5ea18e24d66c649d9c177dcd7
```

这个镜像的 cmdline **不含制作机的 Wi-Fi MAC**（`wifi_mac=` 已去掉），任何一台 warsaw 都能刷。
Wi-Fi 想用本机出厂 MAC 的话，按 [`../system/`](../system/) 自己重打一份并加回 `wifi_mac=<你的MAC>`。

**② 自己构建（开发者）**

见第 6 节「从源码构建镜像」。注意 CI 直接出来的 `loader-shell-warsaw.img`（M1/M2）**不含 root 系统盘**，
只适合开发验证，不能当完整系统用。

---

## 1. 准备电脑环境

### 1.1 安装 platform-tools 并验证

```sh
fastboot --version
# fastboot version 35.x.x-xxxxxxx
```

Windows 上如果 `fastboot` 不是内部或外部命令，说明没加进 `PATH`；也可以在 platform-tools 文件夹里
地址栏输入 `cmd` 回车，在该目录里执行后面的命令。

### 1.2 连接手机前的检查

- 用原装或质量好的数据线；
- 台式机插主板后置 USB 口（前置口/USB Hub 容易掉线）；
- 先别急着刷，按第 2 节让手机进 fastboot，确认 `fastboot devices` 能看到设备再继续。

---

## 2. 进 fastboot（并确认电脑能识别）

HackiOS 这台机器上其实有**两种 fastboot**，序列号不同，命令里要用 `-s <序列号>` 区分：

| fastboot | 屏幕表现 | 序列号 | 用途 |
|---|---|---|---|
| 原生 LK fastboot | 黑底小字 FASTBOOT 界面 | 8 位十六进制（每台不同，例如 `c950b12e`） | **刷分区用这个** |
| UEFI 自带 fastboot | 显示 `REDMI K100 - Select Boot System` 或 `USB Fastboot - warsaw` | 固定 `xnuloader` | 只能用来 `reboot-bootloader` 跳回 LK |

### 情况 A：手机现在是 Android，或已关机

1. 关机（长按电源选关机，或长按电源 10 秒强制断电）；
2. 按住 **音量下 + 电源** 开机，直到出现 fastboot 界面（黑底，顶部有 FASTBOOT 字样）；
3. 电脑上执行：

```sh
fastboot devices
# 例：c950b12e	fastboot
```

看到一行 `<序列号>  fastboot` 就说明识别成功。**记下这个序列号**，下文用 `<序列号>` 代指。

### 情况 B：手机停在 HackiOS 的 UEFI 菜单 / UEFI fastboot

屏幕上显示 `REDMI K100 - Select Boot System` 或 `USB Fastboot - warsaw` 时，UEFI 的 fastboot
序列号固定是 `xnuloader`。先让它跳回原生 LK fastboot：

```sh
fastboot devices
# xnuloader	fastboot

fastboot -s xnuloader reboot-bootloader
```

等约 **8 秒**，手机会重启进原生 LK fastboot，这时再查：

```sh
fastboot devices
# 例：c950b12e	fastboot      ← 序列号变成 8 位十六进制了
```

> `xnuloader` 只是 UEFI 里的临时 fastboot，**不要**对它 `flash`。

### 情况 C：`fastboot devices` 没输出

按顺序排查：

1. 换一根线 / 换一个 USB 口（后置 USB 2.0 口最稳）；
2. Windows：设备管理器看有没有带黄色感叹号的 `Android` / `Warsaw` 设备 → 装 Google USB Driver
   或小米官方驱动；再次拔插；
3. 重新进一次 fastboot（长按电源 10 秒强制重启，再按情况 A 操作）；
4. Linux 上 `lsusb` 看有没有 `05c6:xxxx`（高通）或 `18d1:xxxx`（Google fastboot），没有就是线/口/驱动问题；
5. 还是不行就换台电脑试，确认是手机还是电脑的问题。

---

## 3. 校验下载的镜像

**别跳过这一步**：镜像 96 MiB，下载损坏的话刷进去就是黑屏/砖。

### Windows（PowerShell）

```powershell
Get-FileHash .\boot-ios-warsaw.img -Algorithm SHA256
```

### Linux

```sh
sha256sum boot-ios-warsaw.img
# 或：sha256sum -c boot-ios-warsaw.img.sha256
```

### macOS

```sh
shasum -a 256 boot-ios-warsaw.img
```

输出必须和上面的 `1b7c6c4a…c177dcd7`（或 `.sha256` 文件里的值）完全一致，一个字符都不能差。
顺便确认文件大小是 **100,663,296 字节**。

---

## 4. 刷入 `boot_b`

先确认当前活动槽位：

```sh
fastboot -s <序列号> getvar current-slot
# current-slot: a   或   b
```

然后**只刷 `boot_b`**：

```sh
fastboot -s <序列号> flash boot_b boot-ios-warsaw.img
```

> 电脑只连了一台手机、且处于 fastboot 时，`-s <序列号>` 可以省略；但出现 `xnuloader`
> 和多台设备时一定要带，避免刷错。

成功的输出大致是：

```
Sending 'boot_b' (98304 KB)                        OKAY [  2.5s]
Writing 'boot_b'                                   OKAY [  1.2s]
Finished. Total time: 4.0s
```

**三条禁令：**

- ❌ 不要 `fastboot flash boot ...`（会刷到当前活动槽，可能就是你留着 Android 的 `boot_a`）
- ❌ 不要 `fastboot flash boot_a ...`
- ❌ 不要 `fastboot flashall` / `fastboot update` / 刷别的分区

如果显示的是 `FAILED (remote: ...)`，看第 8 节排查。

如果第 2 步 `getvar current-slot` 显示的是 `a`，刷完 `boot_b` 后还要把活动槽切到 `b`（否则重启还是进 Android）：

```sh
fastboot -s <序列号> set_active b
# 或：fastboot -s <序列号> --set-active=b
```

本来就是 `b` 的话不用切。

---

## 5. 重启进 HackiOS

```sh
fastboot -s <序列号> reboot
```

接下来：

1. 屏幕先黑一会儿，然后出现 **`REDMI K100 - Select Boot System`** 菜单（那行字是早期沿用的叫法，指的就是 warsaw）；
2. 默认选择进入 HackiOS，首次启动**约 40–45 秒**（第一次可能更久，耐心等，别急着断电）；
3. 进入 HackiOS 用户态（锁屏 / 主屏幕）。

如果一直卡在菜单或反复重启，见第 8 节。

---

## 6. 从源码构建镜像（CI，给要自己改的人）

所有构建都在 GitHub Actions 里跑，**只支持手动触发**：仓库页 → **Actions** → 左侧选 workflow → **Run workflow**。

### 6.1 先编内核（`build-kernel-macos`）

- 作用：在 macOS 26 runner 上拉 iola1999 的 `hackios-xnu-kernel`（`k90-port`，commit `4c88b015`），
  打上 `patches-xnu/` 三个 warsaw 补丁，编出 `mach.development.bcm2837`（XNU 12377 内核 v8）。
- 耗时：约几十分钟到 1 小时+（有 240 分钟超时）。
- 跑完后：
  - 在 **Actions → 该次运行** 页面能看到 artifact `xnu-12377-kernel`；
  - 同时会把内核推到 `kernel-artifact` 分支的 `kernel-warsaw-drivers-v3.bin`（历史：`kernel-36u.*`、`kernel-warsaw-drivers-v2.*`）。
  - **记下这次运行的 run id**（浏览器地址栏 `.../actions/runs/<这串数字>` 里的数字）。

### 6.2 组装引导镜像（`build-uefi`）

- Run workflow 时有一个输入 `kernel_run_id`：
  - **留空** = 只出 M1 菜单镜像（没有内核，进不了系统）；
  - **填 6.1 那次的 run id** = 下载那次的内核并打进 payload，得到完整的 `loader-shell-warsaw.img`。
- 另外往 `main` 推送 `patches/**`、`patches-xk/**`、`panel/**`、`scripts/**`、`build-uefi.yml` 的改动时
  也会自动跑一次（仅 M1）。
- 跑完后在运行页面下载 artifact **`loader-shell-warsaw`**，解压得到 `loader-shell-warsaw.img`（2 MB 左右）。
- 注意：这个镜像沿用上游 K90 的 `flashboot.apfs` 启动卷，**不含 root 系统盘**，只能开发验证；
  要能当日常系统用的完整 96 MiB 镜像，看第 7 节。

### 6.3 用户态（可选）

- `build-userland-macos`：编 arm64e 注入库 / 守护程序 / 测试程序，产物 artifact `userland-obj`。
- `build-appleid-macos`：编 Apple ID 用户态（`redwood_anisetted` / `libannibale-store26.dylib` / `redwood_bio_ctl`），
  推到 `appleid-artifact` 分支。**目前尚无成功产物**（最近一次运行未通过）。

### 6.4 把 CI 产物刷进去

拿 `loader-shell-warsaw.img` 替换第 4 节的 `boot-ios-warsaw.img`，其余步骤一样：

```sh
fastboot -s <序列号> flash boot_b loader-shell-warsaw.img
```

---

## 7. 自己改系统盘 / 合成完整镜像

Release 里的 `boot-ios-warsaw.img` 是别人合好的成品；你要改注入库、改 launchd、加回 `wifi_mac=`、
换内核，就按 [`../system/README.md`](../system/README.md) 做，三步：

1. **生成 root 系统盘** `root-warsaw.apfs`：`python3 system/rebuild_root.py --release hackios-k90-v0.3.2 --ipsw ipsw --fw fw --prebuilt system/prebuilt --out root-warsaw.apfs`
   （需要上游 K90 v0.3.2 发行包、iOS 26.6.2 IPSW 解出的 `os.dmg/systemos.dmg/appos.dmg`、你自己手机的 `fw/` 固件；
   `system/prebuilt/` 已带 warsaw 相机配置、媒体库和 Apple ID 用户态）；
2. **打 payload**：用上游 `xnuloader/mkpayload.py` 把 loader、内核、启动卷、root 和 `system/cmdline.txt` 打进 `payload.bin`，
   参数 `--ramdisk-file boot_b:<root 大小>:50331648`（内嵌在 48 MiB 偏移处）、`--identity v57`、`--memsize 340000000`；
3. **封 96 MiB 镜像**：`python3 .../tools/reseal-loader-img.py REFERENCE.img payload.bin -o boot-ios.img`，
   然后 `fastboot -s <序列号> flash boot_b boot-ios.img`。

详细命令、每个输入从哪来、`cmdline.txt` 里 warsaw 专属的值，都在 [`../system/README.md`](../system/README.md)。

---

## 8. 常见问题与排查

| 现象 | 可能原因 / 处理 |
|---|---|
| `fastboot devices` 没输出 | 换线 / 换口（优先主板后置 USB 2.0）；Windows 装驱动；重新进 fastboot；Linux 看 `lsusb` |
| `-s xnuloader reboot-bootloader` 后序列号没变 | 多等几秒（约 8 秒）；仍不变就拔线、长按电源 10 秒重启，再按情况 A 进 |
| `flash boot_b` 报 `FAILED (remote: ...)` | 确认 BL 已解锁；确认 `-s` 后的序列号就是当前 `fastboot devices` 显示的；确认镜像没下坏（第 3 节）；换 USB 口重进 fastboot 再试 |
| `flash boot_b` 报 `Not enough space` / 大小不符 | 下载不完整，重新下载并核对大小 100,663,296 字节与 sha256 |
| 刷完重启还是进 Android | 当前活动槽还是 `a`：`fastboot set_active b` 再 `reboot`（见第 4 节末尾） |
| 屏幕出现 `REDMI K100 - Select Boot System` 菜单，但选了就退回/卡住 | 刷的是不含内核的 M1 镜像 → 用带 `kernel_run_id` 的 build-uefi 重新出镜像（第 6 节）；或者镜像没刷完整 |
| 卡在开机很久（> 2 分钟） | 首次启动 40–45 秒属正常；超过 2 分钟强制重启（长按电源 10 秒）再试一次 |
| 开机后几秒内自己重启循环 | 镜像和机器不匹配（不是 warsaw？）、或刷入过程掉线导致镜像损坏 → 重新进 fastboot 核对 sha 后重刷 |
| 进不了 HackiOS，也回不去 Android | 长按电源 10 秒强制重启 → 按音量下 + 电源进 LK fastboot → `fastboot set_active a` 回 Android，或重刷 `boot_b` |
| 想彻底恢复原样 | `fastboot set_active a` 切回 Android 即可；想连 `boot_b` 都还原，就把官方固件里的 `boot.img` 刷回 `boot_b`：`fastboot flash boot_b boot.img` |
| 连 fastboot 都进不去（真砖） | 用小米官方线刷工具 / 9008（EDL）模式恢复（需要授权账号或售后），别自己乱试其它分区 |

---

## 9. 日常切换：回 Android / 回 HackiOS

- **回 Android**：`boot_a` 一直没动过。
  - 手机重启进 LK fastboot（情况 A：关机后音量下 + 电源），然后：
    ```sh
    fastboot -s <序列号> set_active a
    fastboot -s <序列号> reboot
    ```
  - 若 LK 不支持 `set_active`，就在 `REDMI K100 - Select Boot System` 菜单里选 Android。
- **再回 HackiOS**：`fastboot -s <序列号> set_active b`，再 `reboot`。
- 不想切槽的话，在 `REDMI K100 - Select Boot System` 菜单里也可以手动选要启动的系统（如果菜单支持）。

---

## 10. 刷前先看：已知限制

- ✅ **可以**：开机进 HackiOS，App Store 登录、下载、安装 App。
- ❌ **不可以**：启动从 App Store 下载的加密 App（`cryptid=1`）——一点开就闪退。设备端没有 FairPlay
  解密链路，调试已停止，资料存档在 [`docs/fairplay/`](../fairplay/)。
- App Store 登录需要 PC 侧配套服务（`sapd-oracle` 等），不在本仓库内，**只刷镜像不能登录**。
- 音频 / 摄像头 / 手电等：内核补丁已打（`patches-xnu/`），用户态表现未逐一验收。
- Wi-Fi：默认镜像 cmdline 不含 `wifi_mac=`，Wi-Fi 是否可用/是否用本机出厂 MAC 取决于是否按 `system/` 加回；
  不含时不会用制作机的 MAC（那是别人机器的地址）。

---

## 11. 名词小表

| 名词 | 意思 |
|---|---|
| `warsaw` | REDMI K90 Ultra 的 codename |
| `boot_a` / `boot_b` | A/B 双分区里的两个 boot 槽。Android 在 `a`，HackiOS 刷在 `b` |
| `current-slot` / `set_active` | 当前活动槽 / 切换活动槽的 fastboot 命令 |
| LK fastboot | 高通/小米原生 bootloader 里的 fastboot（序列号 8 位十六进制），能刷分区 |
| UEFI fastboot | HackiOS 的 Mu-Silicium UEFI 自带的 fastboot（序列号 `xnuloader`），只能 `reboot-bootloader` |
| payload / XNUP | xnuloader 的内核容器格式，装 loader、kernel、rdimage、cmdline 等条目 |
| `root-warsaw.apfs` | 内嵌在 `boot_b` 48 MiB 偏移处的 root 系统盘（APFS 镜像） |
| AVB 页脚 | Android Verified Boot 的元数据，位于镜像末尾 |