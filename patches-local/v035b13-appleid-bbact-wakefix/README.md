# 2026-12-26 / 2026-12-27 `v035b10`–`v035b13` 实机进度与补丁归档

当前 `boot_b` 已刷入 **`boot-ios-dual-bb-v035b13-wakefix.img`**（`100,663,296` B，sha256 `78659e008e36b2c9556f239f19c981c27aa1567a4b6e3c1b0e4ae6fae773b560`）。

本轮覆盖四个阶段：

## 1. `v035b10`（`bbtest36`）：Wave-61 + Wave-67 + Wave-70 移植

从 `GIT-LINCC/nx789j-hakios-ios26`（`426b3c3`、`dbad23a`、`0ffb38d`）移植至 K80 Pro 基线：

- **Wave-61（UFS 读写）**：`annibale_ufshc_rw.inc` 写入并发限制为 `16/31` 槽位；`annibale_ufs_rw.inc` 在 `ufs_native=1` 时暴露 `1 MiB` `DKIOCGETMAXBLOCKCOUNTREAD`。
- **Wave-67（GPU Jetsam 回收）**：`MiniIOSurface.h` / `MiniIOSurfaceMemory.inc` 导出非阻塞 `MiniIOSurfaceDrainKept(bool try_lock)`；`AnnibaleGPUMemory.inc` 导出 `annibale_gpu_jetsam_reclaim()`；`bsd/kern/kern_memorystatus.c` 在 `memstat_purge_caches()` 中接入回收，并在 `memstat_do_priority_kill()` 中增加 `250 ms`（10×25 ms）有界等待。
- **Wave-70（锁屏防误触）**：`annibale_input.c` + `MiniAppleARMBacklight.cpp` 新增锁屏前抬手释放、`650 ms` 淡出宽限窗、`<5% / >95%` 边缘误触丢弃、`touch_lock_guard=0` 开关与 `hw.miro_touch_guard` 遥测。

## 2. `v035b11`（`bbtest37`–`bbtest38`）：零虚拟机 Apple ID / App Store FairPlay / iCloud / 独立 APNs

在 M1 上基于 `nx789j-hakios-ios26` + `apple-auth 0.1.3`（合入 `patches/apple-auth-store-v1-md.patch`）+ `mbedtls 3.6.2` + `WindySha/iOSStore` + `Unicorn 2.1.4`（严格 W^X）构建：

- 用户态组件：`libannibale-store26.dylib`（`arm64e`）、`redwood_nacd`（`arm64`，`:19836`）、`redwood_fpdec`（`arm64e`）、`redwood_anisetted`（`arm64e`，`:6969`）。
- 内核 Stage A：合入 `hakios_fairplay.c`、`HakiosFairPlayCore.h`（注册至 `bsd/conf/files`，由 `annibale_input_init()` 初始化）及 `vm_apple_protect.c` 的 `KERN_MEMORY_ERROR` 处理。
- Ramdisk 约束：APFS 根盘保持 `6144` 块（约 50 MB standalone `.bin`）；扩容至 `8192` 块（60 MB）会超出 `xnuloader` 启动缓冲区并报 `boot failed`。
- 真机验收：
  - Apple ID 正常登录；
  - 零虚拟机 APNs 在 `23 s` 内签发（`Apple iPhone Device CA`，`days_remaining=364`，`valid=true`，`apsd_cached=true`）；
  - App Store 可正常下载并启动加密原生应用，`hw.nx789j_fp_stats` 实测 `enabled=1 hook=1 reg=26 max=512 pages=131968 err=0`，自动生成 `/private/var/hakios/fairplay/*.cred`。

## 3. `v035b12`（`bbtest39`）：修复 `CommCenter` `BB not activated` 假无信号

- **根因**：通道重开时 `bb_owner_closed()` 未清理 `bb_act.registered`；瞬态 `UIM_STATUS_CHANGE_IND` 清除了 `slot[].iccid_known/imsi_known` 并发送残缺激活指示；`0xb00c` 仅发一次指示且无延迟确认。
- **修复**：更新 `AnnibaleBasebandPolicy.inc`、`AnnibaleBaseband.cpp`、`AnnibaleBasebandClients.inc`。
- **真机验收**：`modem_state=4`、`kNetworkRegistered`，零 `not activated` / `kEmergencyOnly`；`bt_ready=1` 与 FairPlay 统计均正常。

## 4. `v035b13`（`bbtest42`）：修复锁屏后点击屏幕中间无法唤醒

- **排查**：
  - 先对 Wave-70 `miro_touch_guard` 做了 `touch_lock_guard=0` A/B 对照（确认 `en=0`），仍无法唤醒，排除 Wave-70 为根因。
  - 日志显示 `input26` 进入 `touch detection mode 0x1fe` 后，`backboardd` 连续收到 4 次 `tapToWake` 并转发给 `SpringBoard`，但 `SpringBoard` 全部忽略。
  - 反汇编 `bbtest27/input26-service`（12-25 为指南针/水平仪引入）确认其 `0x100005200` 处的 `TOUCH_MODE_WAKE`（`0xfe`）+ `TOUCH_DOWN` 分支改发了 `_send_touch(0x20000)`（`tapToWake`），而非旧版 `HID_USAGE_POWER`（锁屏键按下+松开）。
- **修复**：见同目录 [patch_input26_wakefix.py](patch_input26_wakefix.py)。将 `0x100005200` 跳转至 `__TEXT` 空洞 `0x100009280`，恢复发送 `HID_USAGE_POWER` 按下+松开，并以原 `com.apple.private.hid.client.event-dispatch` 权限重新 ad-hoc 签名，保留指南针/水平仪/SPU 传感器支持。
- **真机验收**：锁屏后点击屏幕中间正常点亮唤醒，测距仪水平仪与指南针均正常。
- **遗留说明**：`annibale_input.c` 的 `miro_touch_guard` 另有两处小瑕疵（息屏状态重复进入时无条件重置 `dark_entered_ns`、亮屏时未将 `waking_mask` 转回 `active_mask` / 清零），当前不影响锁屏唤醒，后续内核轮次可顺手清理。

## 5. 暂缓项：隔空投送 / AWDL

K80 Pro 无线芯片为 WCN7861（Peach / Brahma，`nw_pk=1`），与 K90 的 WCN7850（`ath12k`）不同。`PeachWmi.c` 锁定单活动 `vdev`（`R(63,1) R(81,1)`）且缺少 `MON_BUF/MON_DST` SRNG 环，离频驻留 / `vdev 1` 会触发固件 RDDM 断言，当前已暂缓。
