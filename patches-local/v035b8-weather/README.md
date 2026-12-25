# K80 Pro（miro）2026-12-25 进展：`v035b1`–`v035b8-weather` 实机验收与补丁归档

本目录归档 2026-12-25 在 REDMI K80 Pro（`miro`，SM8750，iOS 26.6.2 / `23G90`，XNU `12377.121.6`）上完成实机验证并固化至 `boot_b`（`boot-ios-dual-bb-v035b8-weather.img`）的各项修复、板级补丁与校验记录。

## 实测里程碑总览

| 功能 | 里程碑 | 实测结果 |
| --- | --- | --- |
| 通话听筒 / 双扬声器路由 | `v035b1`–`v035b4` | 关免提走顶部听筒（音量合适），开免提切双扬声器外放，音乐外放双扬声器正常；听筒侧键调音量仍待后续修复 |
| 灵动岛居中挖孔适配 | `v035b4` (`bbtest22`) | 灵动岛高度与位置覆盖 K80 Pro 居中前摄挖孔，应用调用态重合 |
| Display SMMU 直出零回退 | `v035b5-mesa26` (`bbtest24`) | 修复 `MiniFramebufferDisplaySmmu.inc` 复用 L3 槽位回退与页表上限，`fb_direct` 实测 `0` 回退 |
| Mesa 26.2.5 + Metal 清理 | `v035b5-mesa26` (`bbtest23`/`25`) | 重编 `arm64e` Mesa 26.2.5 `libannibaleair.dylib`；合入 `supportsMemorylessRenderTargets` / `MTLStoreActionDontCare`，移除 `annibalemetal_completion.inc` 锁内无门控刷屏日志 |
| 9 轴 IMU 与方向重映射 | `v035b6-imu` (`bbtest27`–`27d`) | 合入 `AnnibaleSPU` / `annibale_sensors*` + `lowdma=0xc9238000 lowdma_mb=128`；为 K80 Pro LSM6DSV 添加右手正交重映射 `(-y, -x, -z)`，竖屏/左右横屏自动旋转、测距仪水平仪 `0°`、陀螺仪/加速度计/磁力计/ALS 全部工作 |
| 横屏通知/控制中心错位 | `v035b7-rotfix` (`bbtest28`) | 合入上游 `#57`（`k_01232055.patch`，采样旋转 IOSurface 物理布局），横屏下拉 Liquid Glass 背景无旋转/拉伸错位 |
| TrustZone SCM 等待队列 | `bbtest32` / `v035b8-weather` | 合入上游 `k_c6f00d46.patch` 的 SCM `SLEEP/WAKE` waitq 补丁，解决偶发开机 `PAS_AUTH_AND_RESET(modem, pas=4) -> rc=2` 抢锁无信号 |
| 天气 Mescal 本机签名 | `bbtest33` / `v035b8-weather` | 同步 `hackios-xnu-userland@599731d` 与 K90 `6c6f90d`，注入 `libannibale-mescal.dylib` 并内置 `/annibale/bin/sapd`（Go 1.25.5 + Unicorn 2.1.4）；首次联网自动拉取 4 个 Apple CoreFP 资产至 `/private/var/annibale-sapd/sapd-home`（`SAP session ready in 53.841s`），`signed 20 bytes -> 501 bytes`，桌面天气小组件显示实时温度，天气主程序及搜索新城市均正常 |
| 右侧实体键映射与音量滑块 | `bbtest34` / `v035b9-buttons` | 新增仅注入 `SpringBoard` 的 `libannibale-miro-buttons.dylib`（[miro_buttons.m](miro_buttons.m)），将 `SBButtonBezelGeometryInfo` 按键边缘挤压动画与 `SBElasticValueViewController` 竖屏音量滑块整体迁移并对齐至 K80 Pro 机身右侧实体音量键（`22.0%–35.8%`，中心 `28.9%`）与电源键（`40.8%–48.8%`） |

## 120 Hz 帧率对照实验记录

在当前 K80 Pro `adreno8_gmuclk=0`（`19.2 MHz` 晶振 GMU）与 70–84 fps 桌面滑屏基线下，完成了以下 A/B 对照：

- `bbtest26`（`annibale_cpufreq_frames` + `annibale_ddr` 4224 MHz）：无帧率提升，切应用偶发 SpringBoard 重载，已完整回退。
- `bbtest29`（`adreno8_speed=14` 1100 MHz + `cpus=8`）：相比 `967 MHz` + 6 核无明显提升。
- `bbtest30`（`fb_frameinfo_lead_us=8000`）：无明显变化。
- `bbtest31`（`fb_frameinfo=0`）：帧率退化至 60–67 fps（`flip_taken()` 等待升至 8.2–8.7 ms），确认 `fb_frameinfo=1` 必须保持开启。
- `bbtest32`（`adreno8_ifpc=0`）：无明显帧率提升，遂在 `v035b8-weather` 恢复 `adreno8_ifpc=1` 保留空闲省电。

## 本目录补丁清单

| 补丁文件 | 目标文件 | 说明 |
| --- | --- | --- |
| [audio-amp-earpiece-speaker.patch](audio-amp-earpiece-speaker.patch) | `xnu/files/bsd/dev/annibale/annibale_audio_amp.c` | K80 Pro CS35L45 通话听筒/双扬声器路由与听筒增益修复 |
| [statusbar26-dynamic-island.patch](statusbar26-dynamic-island.patch) | `userland/src/inject/statusbar26.m` | K80 Pro 居中前摄挖孔灵动岛位置与高度适配 |
| [fb-direct-smmu-fallback.patch](fb-direct-smmu-fallback.patch) | `xnu/files/iokit/Kernel/MiniFramebufferDisplaySmmu.inc` | `fbs_map()` 复用 L3 槽位回退至 `fbs_map_page()`，并将 `FBS_MAX_TABLES` / `FBS_MAX_ARENA_PAGES` 扩至 `256` / `64` |
| [metal-completion-nospam.patch](metal-completion-nospam.patch) | `tools/userland-driver/annibalemetal_completion.inc` | 移除持锁无门控的 `sched add cb` / `deliver` 控制台刷屏日志 |
| [miro-imu-orientation.patch](miro-imu-orientation.patch) | `userland/src/services/input26_service.c` | K80 Pro LSM6DSV 右手正交方向重映射 `(-y, -x, -z)`（`det = +1`） |
| [miro_buttons.m](miro_buttons.m) | `libannibale-miro-buttons.dylib`（`SpringBoard`） | K80 Pro 右侧实体音量键/电源键边缘挤压动画与竖屏音量滑块位置映射 |

上游已有提交直接引用的部分不再重复拷贝：
- K90 `v0.3.5` 内核补丁：`AnnibaleSPU` / `annibale_sensors*`（`k_4224b134`, `k_f0ace833`, `k_e8fb589b`, `k_d5fea95d`）、Metal Memoryless 与 SCM `SLEEP/WAKE` waitq（`k_c6f00d46`）、旋转 IOSurface 物理布局采样 `#57`（`k_01232055`）。
- 用户态天气 Mescal 转发与 `sapd`：`iola1999/hackios-xnu-userland@599731d` 与 `iola1999/hackios-redmi-k90-annibale@6c6f90d`（`sapd` 使用 Go 1.25.5 + Unicorn 2.1.4 编译；Apple CoreFP 资产不入库，首次联网在设备端自动拉取至 `/private/var/annibale-sapd/sapd-home`）。
- 传感器配置文件：从本机 K80 Pro 原厂 `super.img`（`vendor_a` + `odm_a`）提取的 70 个传感器配置（含 `sns_reg_config`、`sm8750_lsm6dsv_0.json`、`sm8750_qmc6308_0.json` 等）留在本地，部署于设备 `/private/var/annibale/{vendor,odm,persist}`，不入库。

## 本地归档校验值

原始固件、设备票据、Apple CoreFP 资产、小米传感器配置与启动镜像均留在本地，下表为对应产物的 SHA-256 校验值：

| 产物 | SHA-256 |
| --- | --- |
| `boot-ios-dual-bb-v035b4-direct.img` | `e617a5add7ea55e665febbf5d552fcb27d4978f9e92d001eeda7d7f4cb17a945` |
| `boot-ios-dual-bb-v035b5-mesa26.img` | `e535f6433646a8e956fb3f43b48c9956d29af25059d30e3a4cdad23cb3d69b2a` |
| `boot-ios-dual-bb-v035b6-imu.img` | `46f4b236393e4d7ff9a81115fc5fd2261888f2de62029fdc4f8e20356633ab1c` |
| `boot-ios-dual-bb-v035b7-rotfix.img` | `902de8af74e26f9176c81825cca958ec4663f854e5e50f305bcc204eefbf1bb6` |
| `boot-ios-dual-bb-v035b8-weather.img` | `65e9487ca8ec2219c2f581822441bd0690c5bbd21a048886b64362e2fd222935` |
| `boot-ios-dual-bb-v035b9-buttons.img` | `0bc941464fceff8ee9dabd1f91f90ce794addea29e5a5e250625a25c3a455aa3` |
| `K80Pro-standalone-bbtest33.bin` | `0df3b992e14a26327f1229dc7ceeacf1f22b39460db0288ff2188f3643192731` |
| `K80Pro-standalone-bbtest34.bin` | `a8df13404dd7bcdde0c9d568c8aece6f2b0bf4e83b053644985dcc2c5d14c3d2` |
| `kernel-bbtest32.macho` | `e5a265d9046c5d1a9ce54dbdcfe1bfd010710e75405f47a6db33e81154fe322a` |
| `bbtest23/libannibaleair.dylib` | `dff58b0ea44879048448b885b3398a7c32ab75353be2e914257a6a9edb1ad90a` |
| `bbtest27/input26-service` | `89181daab1d54d9ededb6b95be4d577f5ecfd98a38159c9f935637a2730f7e3e` |
| `bbtest28/libannibalemetal.dylib` | `c9df17d10b697731178453a9176ef3a41059de642ad21dfe0228c5837531805a` |
| `bbtest28/AnnibaleMetal` | `b836cb40a30bb70e9589162ecedc17e4a8db2e90d59a9f6937b92f152fcd2122` |
| `bbtest33/libannibale-mescal.dylib` | `ce9e99e49b82a568f8af1294d02ddfdc4ac6ac250aa7e91467e8cd1092c0f2bc` |
| `bbtest33/sapd` | `6223a7ac64b677f67f2f19385c2082ce786013df8e6678113c86147cbfa74b02` |
| `bbtest34/libannibale-miro-buttons.dylib` | `a74c08116cf6e1d46f44f075880ef2eedd059d50433e4c18044ffc373fd4c9be` |
