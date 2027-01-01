# 新手入门教程：REDMI K80 Pro（miro）运行 HackiOS 26

> 本教程面向第一次接触手机系统移植的读者，目标是把仓库里散落在 `README.md`、`BUILD.md`、`INSTALL.md`、Release 说明和各期实机记录中的信息，整理成一条**按里程碑推进、每一步都可核对**的阅读与操作路线。
>
> 本教程**不是**一键刷机教程，也不能替代上述原始文档。以原始文档和当前 Release 说明为准。

## 0. 先读这一段：三条不可回避的事实

1. **目前没有经过验证的「从纯 Android 首次分区安装」通用安装器。** `INSTALL.md` 明确写明：现有流程适用于「已解锁、已部署 miro 双系统且有原始备份的测试机」。首次划分空间需要按你这台手机的 GPT、容量、文件系统与加密状态单独规划。照抄别人的 LBA、GPT、NVRAM 或相机标定可能直接让手机无法启动。
2. **编译主线需要 Mac + Xcode，WSL 不够。** XNU 内核与媒体/Metal 组件必须在 macOS 上用 iPhoneOS SDK 编译；Linux / WSL 只能承担 APFS 与启动包封装等部分工作。Windows 或纯 Linux 环境无法独立完成从源码到可启动镜像的全流程。
3. **材料必须来自你自己的合法来源。** 仓库不分发 Apple 系统文件或厂商固件。你需要自备 `iPhone18,3` 的 `23G90` IPSW 材料、本机 `apticket.der`、本机 Wi-Fi MAC，以及从自己手机上提取的厂商固件。任何要求你「跳过材料校验」的做法都应拒绝。

刷机涉及解锁 Bootloader、改动分区表与写入 `boot` 分区，可能造成**数据全部丢失、手机变砖、失去保修**。请勿在唯一的主力机上尝试。

---

## 1. 新手该按什么顺序读文档

不要一上来就敲命令。建议按下面顺序阅读，看懂一层再进下一层：

| 顺序 | 文档 | 你会得到什么 |
|---:|---|---|
| 1 | `README.md` 的「支持状态」与「当前状态摘要」 | 哪些功能能用、哪些还在实验中、哪些完全没做 |
| 2 | 本教程第 2–4 节 | 名词、环境、材料清单，先判断自己能不能开始 |
| 3 | [v0.1.0 Release 说明](https://github.com/fangliyan473-svg/hackios-redmi-k80Pro-miro/releases/tag/v0.1.0) | 版本基线、`--base-root-apfs` 推荐路线、完整自备材料、安全提醒 |
| 4 | `INSTALL.md` | 备份、临时试跑、切槽、故障恢复的实际命令与前提 |
| 5 | `BUILD.md` | 两条构建路线（已有启动包 / 从源码准备组件）与 APFS 生成记录 |
| 6 | `docs/FIRMWARE.md`、`docs/ROOT_APFS.md` | 本机固件提取与根盘重建 |
| 7 | `docs/CURRENT_STATUS_*.md`、`patches-local/` | 历次实机验证的细节与踩坑记录 |

---

## 2. 名词速查

| 名词 | 通俗解释 |
|---|---|
| `miro` | REDMI K80 Pro 的开发代号；`24122RKC7C` 为机型号 |
| SM8750 | 骁龙 8 至尊版，本项目的目标芯片（Adreno 830 GPU） |
| HackiOS | 社区在 Android 手机上引导 iOS 的移植体系；目标系统为 iOS 26.6.2（`23G90`，`iPhone18,3`） |
| XNU / UEFI / BootShim | 启动链上的几个层次：UEFI 负责板级初始化与启动菜单，XNU 是 macOS/iOS 内核，BootShim 衔接手机引导程序与 UEFI |
| XNUP | 打包好的内核 + ramdisk + 引导参数载荷，是启动 iOS 的核心文件之一 |
| `boot_a` / `boot_b` | 手机的两套启动槽。本测试机布局为 **Android 在 A 槽、loader 在 B 槽**，冷启动由 B 槽显示 iOS / Android / 诊断菜单 |
| APFS | Apple 文件系统。iOS 系统卷和系统数据卷都以 APFS 镜像形式存放在手机分区里 |
| `root.apfs` / `system26.apfs` | 前者是约 24 MiB 的根盘（包含启动服务与注入库），后者是约 11 GiB 的 iOS System 卷 |
| `standalone.xnup` / `boot.img` | 临时试跑用的独立载荷 / 可写入 `boot_b` 的双系统启动镜像 |
| `fastboot` / `adb` | Android 引导程序与调试工具；不同模式（`Android Bootloader`、`fastbootd`、`xnuloader`）可执行的命令不同，**不可混用** |
| IPSW / `apticket.der` | 官方 iOS 固件包 / 与本机对应的签名凭据；本项目的材料须来自你有权使用的 `iPhone18,3` `23G90` 固件与你自己手机的凭据 |
| WSL | Windows Subsystem for Linux。可做 APFS/封装的辅助环境，**不能替代 macOS 编译主线** |

---

## 3. 开始前自查：我适合动手吗？

逐项打勾，任何一项不满足就不建议继续：

- [ ] 手机是 **REDMI K80 Pro（`miro` / `24122RKC7C`）**，不是 K80、K80 至尊版或其他机型
- [ ] 已解锁 Bootloader，且有一台**可以接受变砖风险的备用机**
- [ ] 有一台 **Mac（Apple Silicon 已实测可用）**，可安装 Xcode 与 iPhoneOS SDK
- [ ] 能取得有权使用的 `iPhone18,3` iOS 26.6.2（`23G90`）材料：解密后的 `os.dmg`、`systemos.dmg`、`appos.dmg`
- [ ] 能从自己手机取得 Wi-Fi MAC、`apticket.der` 与 7 个厂商固件文件
- [ ] 已通读 `INSTALL.md` 第 1 节，并理解「备份」不只是备份 `boot`
- [ ] 接受：当前版本待机功耗高、发热明显、游戏与蓝牙仍有已知问题
- [ ] 接受：**写入分区前必须自己确认每一条命令与每一个 LBA**，不把写盘操作全权交给 AI

---

## 4. 环境准备

### 4.1 电脑系统怎么选

| 系统 | 能做什么 | 不能做什么 |
|---|---|---|
| **macOS（推荐，主线必需）** | 编译 XNU 内核、媒体/Metal 组件；`hdiutil` 挂载镜像；`fetch → stage` 生成 `root26.apfs` / `system26.apfs`；签名检查 | — |
| Linux / WSL2 | APFS 处理、启动包封装与部分 `tools/miro.py` 步骤 | 不能完成主线内核与组件编译；缺少 `hdiutil` 与 Xcode SDK |
| Windows 原生 | 仅编辑文档、查看日志 | 不支持直接构建；克隆时须用 `git -c core.autocrlf=false clone` 避免换行符破坏脚本 |

macOS 主线实测环境（见 `BUILD.md`）：macOS 27.0.1、Xcode iPhoneOS SDK 27.3、GNU make（`gmake`）、Git、Python 3.9+、rsync、`hdiutil`、arm64 版 `7zz` 26.06（Apple Silicon 上 x64 版会报 `bad CPU type`）。

### 4.2 目录与路径规范

- 构建产物、本地配置、固件与密钥**放在仓库之外**，不要提交到 Git。
- 工作目录**不要包含空格**：上游脚本存在未加引号的路径，空格会导致构建失败。
- 在仓库根目录执行 `BUILD.md` 列出的入口命令，不直接调用 `scripts/legacy/` 中的历史脚本（其中残留旧电脑绝对路径，仅供查阅）。

```sh
# 克隆仓库（Windows 上额外加 -c core.autocrlf=false）
git clone https://github.com/fangliyan473-svg/hackios-redmi-k80Pro-miro.git
cd hackios-redmi-k80Pro-miro

# 在仓库同级建立独立的构建与配置目录
mkdir ../miro-build
cp config/miro.example.json ../miro-build/config.json
```

编辑 `../miro-build/config.json` 中的本地路径；路径相对该配置文件解析，跨电脑使用时各自维护一份。

---

## 5. 材料清单与合法来源

`v0.1.0` 发行包只负责本地合成 `K80Pro-standalone-v0.1.0.bin` 与 `boot_b` 启动镜像，**不包含**下表任何材料。

### 5.1 推荐路线：已有 K80 Pro 旧根盘升级（`--base-root-apfs`）

| 材料 | 用途 | 来源 |
|---|---|---|
| 本机出厂 Wi‑Fi MAC | 恢复无线网卡身份 | 自己的手机 |
| 本机 `23G90` 对应的 `apticket.der` | 启动票据 | 自己的设备与对应固件 |
| 旧根盘 `root.apfs` | 自动保留 `com.apple.*.plist`、`bluetoothd`、`CMCaptureResources/V57/*`、`xpc/launchd.plist` | 你已有 K80 Pro 启动包 |

### 5.2 从零组装时额外需要

| 材料 | 说明 |
|---|---|
| 双系统分区与 `system26.apfs` | 发行包**不含系统卷本身**；`BUILD.md` 已验证可由 `23G90` 原始镜像经 `fetch → stage` 生成，但候选镜像尚未实机启动 |
| `System/Library/LaunchDaemons/com.apple.*.plist` | 来自官方 `23G90` IPSW |
| `bin/bluetoothd` | 来自官方 `23G90` IPSW，缺失则蓝牙不生效 |
| `lib/CMCaptureResources/V57/*`（16 个 plist） | 来自官方 `23G90` IPSW，缺失则完整相机配置不生效 |
| `xpc/launchd.plist`（launchd 缓存） | 基于 `23G90` LaunchDaemons 生成，并合并 `com.redwood.anisetted` / `com.redwood.nacd`、`com.apple.CommCenter` 等配置；模板见包内 `root/LaunchDaemons/` |
| 7 个本机提取厂商固件（`--fw-dir`） | `caldb.bin`、`camera-ov20b-front-mode4.tab`、`camera-ov20b40.isp`、`camera-ovx8000-wide-mode24.tab`、`camera-ovx8000.isp`、`gen80000_zap.mbn`、`vpu35_4v.mbn` |

> 相机校准与传感器固件必须对应你自己的设备与模块，**不能把其他机型的标定直接套到 miro**。

---

## 6. 全流程总览（按里程碑推进）

```text
M0 只读检查与材料核对  →  M1 完整备份并校验  →  M2 拆包/构建与离线校验
        ↓                                                ↓
M4 故障恢复预案  ←  M3 临时试跑（不写 boot）  ←  仅通过 M2 后才进入 M3
        ↓
M5 已有双系统的 boot_b 更新与切槽（条件严格匹配时）  →  M6 真机验收
```

**铁律**：每一步先做只读检查；任何一步报错就停下，不「顺手改一下再试」。任何写入操作前，都必须先确认设备序列号、当前模式、槽位、分区大小与备份文件哈希。

---

## 7. M0–M1：只读检查与备份

### 7.1 只读检查

在 Android 中开启 USB 调试，只连接一台设备，确认电脑识别的序列号属于本机：

```sh
adb devices
adb shell getprop ro.product.device
adb shell getprop ro.boot.slot_suffix
adb shell ls -l /dev/block/by-name
```

核对 `ro.product.device` 是否为 `miro`，并记录当前活动槽。若分区名、容量或 GPT 与 `INSTALL.md` / `docs/CURRENT_STATUS_20261220.md` 的记录不符，**停止后续写入**。

### 7.2 必须备份的范围

仅备份 `boot` 无法恢复数据卷。对已部署双系统的设备，至少保存：

- 个人数据与应用的可恢复备份
- 验证过的原厂恢复包
- `boot_a`、`boot_b` 完整镜像
- GPT 主表与备份表（须覆盖相应 LUN，按实机逻辑块大小读取）
- `darwin`、`darwin_var`、`darwin_nvram` 分区镜像
- 设备专属校准数据
- 离线的独立副本（不要只放在手机上）

`INSTALL.md` 给出的只读 `boot` 备份示例（需已 root 的 Android）：

```sh
set -eu
mkdir miro-backup && cd miro-backup
for part in boot_a boot_b; do
  dev=/dev/block/by-name/$part
  bytes=$(adb shell su -c "blockdev --getsize64 $dev" | tr -d '\r')
  adb exec-out su -c "cat $dev" > "$part.img"
  test "$bytes" -gt 0
  test "$(wc -c < "$part.img")" -eq "$bytes"
done
shasum -a 256 boot_a.img boot_b.img > SHA256SUMS
shasum -a 256 -c SHA256SUMS
```

本地哈希只能检查备份文件后续有没有变化，还应与设备端只读摘要或第二次独立读取对照。已挂载的数据卷会持续变化，完整分区备份应在离线、未挂载状态下完成。

---

## 8. M2：拆包、构建与离线校验

`BUILD.md` 区分两条路线：

- **路线一（已有同机型完整启动包）**：适合先验证封装流程。执行 `tools/miro.py "$cfg" split → verify → xnup → boot`，最后用 `cmp` 与原镜像逐字节比对。仓库已验证原版启动包拆装后逐字节一致。
- **路线二（从源码准备组件）**：适合需要修改内核或用户态时。执行 `tools/prepare.py "$cfg"` 拉取并叠加锁定的上游源码与补丁，然后在 **Mac** 上编译内核与媒体组件，再重新封装。

涉及系统卷时，先准备 `ipsw_dir` 中可挂载的 `os.dmg`、`systemos.dmg`、`appos.dmg`，依次执行 `fetch`、`stage`、`root`；可用 `check-system` 只读校验 System 卷（单一 APFS 卷、SystemVersion.plist 为 iPhone OS 26.6.2 / 23G90、两个可执行 launchd、arm64e 主缓存）。

**重要**：离线校验通过 ≠ 能实机启动。布局检查不能证明所有子缓存、文件内容与签名完整，也不能代替真机验证。

---

## 9. M3：临时试跑（不替换 boot 分区）

仅在已进入 `xnuloader` 的恢复状态下执行，传入独立 XNUP：

```sh
fastboot devices
fastboot -s xnuloader stage /path/to/standalone.xnup
fastboot -s xnuloader oem run
```

任一步报错立即停止。试跑不会替换 `boot` 分区，但系统启动后仍可能更新数据卷。需要逐项检查：启动日志、桌面、触控、存储、相机、Wi‑Fi、睡眠唤醒，以及**再次冷启动**。若卡在开机或出现 panic，保存日志并退回原镜像；仅通过主机校验的候选包不应持久化。

---

## 10. M5：已有双系统的 `boot_b` 更新与切槽

> **只适用于已确认与测试机布局完全相同，且已通过临时验证的设备。**

必须同时满足：

- 当前处于 **Android Bootloader**（不是 `fastbootd`，也不是 `xnuloader`），设备标识为真实 fastboot 序列号
- `fastboot getvar product` 为 `miro`
- `boot_b` 原为 loader，容量恰为 `100663296` 字节（`0x6000000`）
- 新 `boot.img` 为完整镜像，且原 `boot_b` 已备份并校验
- 电量充足、连接稳定，中途不拔线

```sh
fastboot devices
fastboot getvar product
fastboot getvar current-slot
fastboot getvar partition-size:boot_b
# 全部核对无误后才执行：
fastboot flash boot_b /path/to/verified-boot.img
```

启动菜单：冷启动显示 iOS / Android / Fastboot Diagnostics，5 秒倒计时，音量上下移动、电源键确认，默认自动进 iOS。从 Android 切回 iOS 的可靠方式是调用 BootControl HAL（或 `fastboot set_active b`）；仓库提供了 KernelSU 模块 `scripts/dualboot_ios_switch/` 的一键 Action。**不要从 Android root 手工改 GPT 活动槽**，实测曾导致 bootloader 落入 Fastboot。

---

## 11. 常见错误与恢复

| 现象 | 处理原则 |
|---|---|
| 分区名、容量或 GPT 与文档不符 | 停止写入；保存当前布局与备份，按原厂救援流程处理 |
| `boot_b` 更新后无法启动 | 优先回到 A 槽 Android；确认备份哈希与设备身份后，在 Android Bootloader 下用 `fastboot flash boot_b /path/to/miro-backup/boot_b.img` 恢复原件 |
| A 槽也无法启动 | 停止一切写盘；切槽与恢复 `boot` 都不能修复分区表或撤销数据卷修改 |
| 提示 USB 规则或 `fastboot devices` 无输出 | 换数据线/接口，按 `INSTALL.md` 补充 udev 规则 |
| `root.apfs` 扩大到 8192 块后 `boot failed` | 超出 `xnuloader` 缓冲区；保持 `--blocks 6144` |
| 开启 `ipa_data=1` 后热重启异常 | 一律冷重启，不做 `oem stop` → `oem run` 热重启 |

**绝对禁止**：写入 Android 分区（`boot_a`、`vendor_boot_a`、`vbmeta*`）与 `LUN 5`（`modemst1/2`、`fsg`、`fsc`）；把 `root.apfs`、`system.apfs` 或 `standalone.xnup` 直接写进 `boot`；擦除 `userdata`；重新锁定 Bootloader。

---

## 12. 新手最容易踩的六个坑

1. **以为装个 WSL 就能全程交给 AI。** WSL 无法完成 macOS 主线编译，更不能替你承担分区表写错的风险。
2. **拿别人的备份或镜像直接刷。** 设备专属的 MAC、`apticket.der`、Wi-Fi/相机校准与 GPT 布局不可跨机复用。
3. **分不清三种模式。** `Android Bootloader`、`fastbootd`、`xnuloader` 接受的命令不同；`fastboot flash boot_b` 必须在 Android Bootloader 下执行。
4. **只备份 `boot` 就动手。** 恢复数据卷、分区表和校准需要齐全且离线校验过的备份。
5. **把「离线校验通过」当成「能开机」。** 必须完成临时试跑和再次冷启动。
6. **把实验版当日常系统。** 当前 `v0.1.0` 待机功耗高、发热严重，蓝牙、游戏、复杂安装负载与部分相机功能仍有未闭环问题。

---

## 13. 如何让 AI 安全协助

仓库 README 提供了「让 AI Agent 引导」的提示词。新手使用时建议进一步收紧边界，例如：

```text
请先阅读本仓库的 README.md、docs/BEGINNER_GUIDE.md、BUILD.md 和 INSTALL.md。
我的设备是【机型/槽位/系统】，电脑是【系统/SDK】，已备材料是【清单】。
请先只做只读核对，列出我缺少的材料与风险，并给出下一步里程碑；
任何涉及 fastboot flash、dd、分区表、GPT、APFS 写入的命令，
必须先列出完整命令、目标设备标识、预期字节数和我需要核对的备份哈希，
等我明确确认后再继续。不要自行推断或复用其他设备的 LBA。
```

**可以放心交给 AI**：解释文档与名词、核对命令参数、检查哈希与文件大小、整理备份清单、分析日志、按里程碑提醒下一步。

**必须自己把关**：材料来源的合法性、设备序列号与槽位确认、备份完整性、每一个写盘命令与实际执行。

---

## 14. 当前功能预期（v0.1.0）

- **已验证可用**：iOS 26.6.2 启动到锁屏/桌面；零虚拟机 Apple ID / iCloud / 独立 APNs / App Store FairPlay / TrollStore；双系统启动菜单与 Android 数据保留；Wi‑Fi；触控与点击唤醒；双扬声器与听筒；9 轴 IMU 与自动旋转；天气小组件与灵动岛；手电筒与亮度；5G SA 与双卡 VoNR / IMS 短信。
- **部分可用/实验中**：相机（后摄预览约 60 fps、录像约 28–30 fps；前摄方向与对焦已验证，但白平衡与拍摄延迟仍有问题）；蓝牙与音频（固件下载偶发卡住、A2DP 受限）；图形（桌面约 70–84 fps，3D 游戏与高刷待优化）；电池温控（充电约 42 °C 会锁定性能档）；大体积 IPA 安装与长时高负载。
- **尚未实现**：定位、隔空投送 / AWDL、屏幕镜像、CarPlay。

---

## 15. 文档索引

- [README.md](../README.md) — 项目总览与支持状态
- [BUILD.md](../BUILD.md) — 源码、APFS 与启动包构建
- [INSTALL.md](../INSTALL.md) — 安装、备份、双系统与恢复
- [docs/FIRMWARE.md](FIRMWARE.md) — 本机固件提取、相机模式表与根盘集成
- [docs/ROOT_APFS.md](ROOT_APFS.md) — `root.apfs` 工具与使用
- [docs/CURRENT_STATUS_20261220.md](CURRENT_STATUS_20261220.md) — 双系统布局与 APFS 扩容实测记录
- [v0.1.0 Release 说明](https://github.com/fangliyan473-svg/hackios-redmi-k80Pro-miro/releases/tag/v0.1.0) — 发行包内容与自备材料清单
