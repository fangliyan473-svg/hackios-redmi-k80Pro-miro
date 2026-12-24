# K80 Pro（miro）蜂窝基带与双卡验收

2026-12-24 的交接记录显示，`bb-final` 在现有 K80 Pro 双系统环境完成蜂窝数据、通话和短信验证。`bb-dsds` 修复副卡信号格缺失，随后完成 B 槽冷启动验证。

| 功能 | 实测结果 |
| --- | --- |
| 5G SA 数据 | 移动数据可用，`pdp_ip0` 双栈 |
| 双卡 VoNR | 中国移动和中国联通测试卡均完成双向通话 |
| IMS 短信和 RCS | 两张测试卡均完成双向 IMS 短信，中国联通卡验证 RCS |
| 双卡信号显示 | 控制中心与状态栏显示原生双卡信号格，测试时移动 4/4、联通 3/4 |
| 冷启动 | 设备从 B 槽进入 iOS，蜂窝服务和蓝牙完成初始化 |

当前结果适用于上述测试机、两张测试卡和已部署的系统环境。其他运营商、漫游、紧急呼叫和首次安装仍待独立验证。

## 源码范围

`bb-final` 记录包含 IPA 5.5 和基带服务移植、低地址 DMA 缓冲适配、VoNR 媒体链、短信服务崩溃修复，以及移除覆盖原生信号显示的旧用户态钩子。`bb-dsds` 在该基础上补齐 CommCenter 使用的双卡状态字段。

[dsds-status.patch](dsds-status.patch) 针对 `bb-final` 构建树的 `xnu/files/bsd/dev/annibale/annibale_bb_activation.h`。字段布局参考 [xiaomi15ultra 移植中的 Coachz 基带桥接实现](https://github.com/Chiron525/ios-27.2-on-xiaomi15ultra/tree/2c940f8/package/qcom-baseband/baseband)。补丁已在 M1 前置文件上验证能重现目标头文件，主机测试覆盖默认字段、扩展双卡字段和缓冲区边界。

本目录提供双卡状态补丁和验收记录。完整基带构建与从干净源码树重建仍待整理。原始固件、设备票据、SIM 数据和启动镜像留在本地。

## 本地归档校验值

下表 SHA-256 已重新计算并与交接记录一致。

| 产物 | SHA-256 |
| --- | --- |
| boot-ios-dual-bb-final.img | `4f5bf6a3fdd9ed1c5fcae43e29d4fbb0392b4102d99edf65ab163de6cfc825a6` |
| boot-ios-dual-bb-dsds.img | `2bc3be64b4b9e55ec4e6bca689b5fcc766242391c5f202320de859beff4411f5` |
| K80Pro-standalone-bbtest5-stage3.bin | `2cec4038cd3874bcdbf414eb02c1757e8e3ee13f14f672dfe1f9370161ca4c2b` |
| kernel-bbtest5.macho | `584984fe613e07c2e9f2e8dc190da514dc0a01283d43f2a090291a1f259010ce` |
