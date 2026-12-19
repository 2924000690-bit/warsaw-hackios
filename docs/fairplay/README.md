# FairPlay / 加密 App 离线解密 —— 调试存档（已停止，未完成）

状态：**到此为止，不再修**。这份文档记录做过什么、卡在哪、有哪些坑，给以后接手的人少走弯路。
结论先行：**没打通**，没有产出 `credential.bin`；HackiOS 上从 App Store 下载的加密 App（cryptid=1）
仍然一启动就闪退。

## 1. 问题

- App Store 的登录、下载、安装都已可用（dbg30 基线的 `boot_b`），但下载的 App 是加密的，
  启动时由系统 FairPlay 链路（`fairplayd` ↔ `CoreFP.framework` ↔ `storedownloadd` 等）解密。
- HackiOS 上这些组件是硬塞进来的 macOS 二进制，没有可用的 iOS `fairplayd` 服务，
  所以 App 一启动就闪退。
- 选定的路线（拒绝 “只当下载器” 的 Option B）：照搬
  [GIT-LINCC/nx789j-hakios-ios26](https://github.com/GIT-LINCC/nx789j-hakios-ios26) 的做法 ——
  `redwood_fpdec --offline-decrypt` 离线解密 + `ldid` 重签，凭据是 16 字节的 `credential.bin`，
  需由自己美区 Apple ID 的 dsid / mac 派生。

## 2. 做了什么

### 2.1 二进制准备（从 macOS 26.7.3 取 arm64e 切片）

- 切片：`fairplayd_arm64e.bin`、`CoreFP_ios.dylib`（30 MB）、`storedownloadd_ios.bundle`、
  `AMPLibraryAgent_ios.bundle`（大二进制不入库，只留处理脚本：`split_corefp.py`、`mk_tar.py`）。
- `libfix.c` → `libfix.dylib`：补齐 `storedownloadd` 缺的 import（`Authorization*`、
  `syslog$DARWIN_EXTSN`、`__kCFURLWriterBundleIdentifierKey`）。`chk.log`：imports=389、
  抽查 207 个只缺 `__kCFURLWriterBundleIdentifierKey` 一个。
- `patch_add_dylib.py`：给 bundle 的 Mach-O 追加 `LC_LOAD_DYLIB`（挂上 libfix）；
  `patch_corefp.py` / `patch_fix.sh`：把 CoreFP 的 CoreFoundation 依赖路径改短；全部 `ldid` 重签。
- 静态检查工具：`chk_imports.c`、`missing_imports.py`、`imp_grep.py`（找缺失 import）；
  `chk_syms.c`（设备端 dlsym 检查，`symchk.log` 确认 iOS 26 上 `SecCms*` / `SecTrust*` /
  `SecPolicyCreateWithProperties` / `SecTaskCreateWithAuditToken` / `MGCopyAnswer` 全在）。

### 2.2 设备端：进程内跑 `fairplayd`

- 宿主程序：nx789j 的端到端程序改造版 `e2e_arm64e_wait_long`（`mk_long3.py` 生成，带高密度 PC 采样）。
  启动器 `fp_launch.c`：设 `DYLD_INSERT_LIBRARIES=/tmp/fp_test/libinproc_fpd.dylib`、
  `FP_IOFILL=00`、`FP_FPSD_ROOT`、`FP_MAC_HEX=10ffe08c2d8a`、`FP_DSID=22291784221`。
- `mk_inproc3.py` → `libinproc_fpd.dylib`（`build_inproc.sh` 编）：进程内 interpose
  `ptrace` / `bootstrap_check_in` / `bootstrap_look_up` / XPC / `CFRunLoop` /
  `IOConnectCallStructMethod`（带 sel 与返回地址日志）/ `_os_log_impl` /
  Security 全套（`SecTrust*`、`SecCms*`、`SecCertificate*`、`SecPolicyCreateWithProperties`、
  `SecTaskCreateWithAuditToken`）/ `MGCopyAnswer` / `open` / `dlopen` / `vm_remap`，
  并把每次调用写进 `/tmp/fp_test/inproc.log`。

### 2.3 采样分析

`mk_long3.py` 在宿主里去掉 `usleep`，用 1M 项的 u64 数组记录 `fpd_main` 期间的 PC，
结束写 `/tmp/fp_test/trace.bin`（`logs/trace.bin`，214 KB）。
分析脚本：`trace_an.py`（频次直方图）、`segs.py`（压成 run 段）、`trace_idx.py`（按序号看轨迹）、
`adump.py`、`dis_hot.sh`（反汇编热点）。

## 3. 结果与卡点

`logs/run.log`（宿主）+ `logs/inproc.log`（注入库）：

- `worker created rc=0`；`calling fpd_main=0x103ceb068`（`fpd_base+0xbe7068`）；
  `fpd_main returned rc=0 nsamples=26743`。
- `is_ready=1`；`sd_load rc=0`、`amp_load rc=0`；`dlopen CoreFP` 成功，5 个混淆导出
  （`WIn9UJ86JKdV4dM`、`X46O5IeS`、`YlCJ3lg`、`lxpgvVMLd0S7uRl`、`dku592fbFAj`）dlsym 均非空。
- **卡点**：`fpd_main` 做完 `IOConnectCallStructMethod`（sel=22 / 23 / 21）之后**直接 `return 0`**，
  从没调用 `xpc_connection_create_mach_service` / `CFRunLoopRun` 去注册 `com.apple.fpsd`，
  于是 worker 里的 `sd_ctx`（`FPContextCreate`）永远阻塞在
  `bootstrap_look_up com.apple.fpsd`（`inproc.log` 最后一行）。
- `inproc.log` 证明 `fairplayd` 初始化全程**没有调用任何 Security / MGCopyAnswer 函数**，
  也没打 `os_log` —— 校验逻辑是内联的混淆代码，读不到任何语义日志。

### 采样看到的东西（26.7.3）

- `fpd_main` 期间 26744 个样本：fairplayd 内 22088 个，压成 993 段 run / 408 个不同 PC。
- sel=21 返回后（返回地址 `0xe7994`，随后 `0xe8d78`）又跑了约 480 段混淆代码；
  末尾 idx 990：`0xe86a4` → `0xbea3b0`（ret）→ `0x3e314`（栈保护 epilogue
  `eor w0,w8,w12`）→ 返回外部。
- 判定链特征：`kr==0` 被编码成与常量 `0x4d53dc9f` 比较（如 `0xe79bc`、`0xe8e64` 比较
  `[x21+0xec]`）；dispatch 走 `ldr x8,[x24,w8,uxtw#3]; .word d73f0911` 式认证跳转。
- 参考仓对应 15.8.3 的补丁点 `text_fo+0xc88760`（`cbnz w8` → `mov w8,#1`）在 26.7.3 的
  同一偏移处是 `0x521d710b`，对不上；周围全是平坦化混淆，找不到可以定点的 “补丁点”。

## 4. 踩过的坑

| 坑 | 结论 |
|---|---|
| interpose `sysctlbyname` | 进程在 dyld 启动阶段直接死 → **不要拦**，已移除 |
| interpose `_os_log` | 这个符号不存在，拦不到；改拦 `_os_log_impl` |
| interpose 库链接 | 需要 `-Wl,-undefined,dynamic_lookup`，且被拦函数要手写 `extern void X(void);` 声明 |
| `storedownloadd` 缺符号 | 只缺 `__kCFURLWriterBundleIdentifierKey`，用 `libfix.dylib` 提供 |
| `chk_syms` | iOS 26 上 `SecCms*` / `SecTrust*` 系列符号全在，所以 Security interpose 方案本身可行 |

## 5. 没走完的路（如果以后还想试）

1. 在 Mac 上切到真实场景抓 `FairPlayIOKit` 的 552 字节应答，做回放（当时“曾考虑未做”）。
2. 换 macOS 15.8.3（Sequoia）的 arm64e 切片 —— 与参考仓已知的补丁点 `text_fo+0xc88760` 对齐。

## 6. 文件索引

```
docs/fairplay/
  README.md                 本文件
  scripts/                  文本脚本（原样存档，路径里的 /mnt/d/... 是当时 WSL 下的工作路径）
    mk_inproc3.py           生成 libinproc_fpd.dylib 的 C 源码（含 ILOG 与全部 interpose）
    build_inproc.sh         编译注入库（-Wl,-undefined,dynamic_lookup）
    libfix.c / build_fix.sh 补 import 的 libfix.dylib
    patch_add_dylib.py      追加 LC_LOAD_DYLIB
    patch_corefp.py         改 CoreFP 的 CoreFoundation 路径
    patch_fix.sh            CoreFP + bundle 打补丁并 ldid 重签的收尾脚本
    split_corefp.py         切 CoreFP 的 arm64e 切片
    mk_tar.py               把设备端 /tmp/fp_test 打包
    fp_launch.c             宿主启动器（环境变量）
    mk_long3.py             生成带 PC 采样器的 e2e_arm64e_wait_long
    chk_imports.c / missing_imports.py / imp_grep.py   缺失 import 检查
    chk_syms.c              设备端 dlsym 存在性检查
    trace_an.py / segs.py / trace_idx.py / adump.py / dis_hot.sh   采样轨迹分析
  logs/
    run.log                 宿主打印（fpd_main 返回、sd/amp 加载、CoreFP dlsym）
    inproc.log              注入库日志（open/dlopen/…/bootstrap_look_up com.apple.fpsd）
    chk.log                 storedownloadd 缺失 import 检查
    symchk.log              设备端符号检查
    trace.bin               高密度 PC 采样（1M × u64，实际用了 26744 个）
```

设备上没有清理：`/tmp/fp_test/` 里仍是带日志的 `libinproc_fpd.dylib`（93824 B）、
带 trace 的 `e2e_arm64e_wait_long` 等；`boot_b` 仍是当时的调试基线。