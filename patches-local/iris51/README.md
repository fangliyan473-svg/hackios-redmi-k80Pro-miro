# 2026-12-24 · K80 Pro（miro）iris46–iris51 实机进度

交接记录显示 iris51 已在现有双系统设备的 B 槽冷启动并进入 iOS。前一轮相机、Iris AVC 和麦克风成果见 [iris42](../iris42/README.md)。

| 版本 | 进展与验证 |
| --- | --- |
| iris46 | 后台 CPUMON 增加首次命中后的二次监测，ath12k 主动扫描驻留时间由 50 ms 调至 30 ms。实机启动、Wi-Fi 关联和 ARP 收发通过。仍缺专门的后台负载验证。 |
| iris47 | 测试环境中的 Wi-Fi 开发传输服务开机连接成功。100 MB 往返 SHA-256 一致，上传约 6.89 MiB/s，下载约 18.77 MiB/s。USB fastboot 仍可用。开发服务仅记录实测结果，生产部署未验收。 |
| iris49 | 修复锁屏长按进入壁纸编辑时的黑屏。SpringBoard 隐藏无宿主容器或可见内容的 PosterBoard 根视图，宿主挂载后恢复。实机进入画廊并左右滑动通过，B 槽冷启动也通过。 |
| iris51 | 补齐 MobileAsset 初始化依赖的设备树元数据。实测 mobileassetd 与内建下载服务保持运行，HTTPS 任务恢复，观察窗口内未新增对应崩溃。 |

空间场景仍无法完成加载。日志记录了安全资产个性化返回 ENOSYS，以及部分流式解包失败。引导菜单在 USB 重启场景仍有偶发冻结，记录中的冷启动验证经手动硬重启后完成。

## 补丁

补丁与该阶段对应的构建树前置版本配套。本次从 M1 取回前置文件，五份补丁均通过 git apply --check。CPUMON 路径相对展开后的 XNU 源码树，其余路径按各补丁文件头对应到内核或用户态树。

- inject_sb26_poster_root_fix.patch 包含 iris49 的 SpringBoard 修复。
- GenericARMPE_chosen_img4.patch 包含 iris51 的设备树元数据修复。
- cpumon.patch、ath12k-dwell.patch、cpufreq.patch 记录此前合入的调度、Wi-Fi 和温控增量。Wi-Fi 补丁针对构建生成的 ath12k 树。
- 当前目录覆盖选定增量。从干净源码树完整重建 iris51 尚未验证。

## 本地归档校验值

本次同步重新计算了以下文件的 SHA-256，并与交接记录核对一致。

| 产物 | SHA-256 |
| --- | --- |
| boot-ios-dual-iris49.img | 04262fbc9fe4bf7d18a895d12fc368a0376e57a5037103067bb70d3b50adfb7a |
| boot-ios-dual-iris51.img | c96220e5db330e6543b9082d9a59beaddec2c42730642ef9851ac7466efc3118 |
| K80Pro-standalone-iris51.bin | e94fb835514b1cc5c178adfe6c59721e6d538f9c05511decb52f0f8b61a1e267 |
| kernel-iris51.macho | 1aa4833137673e6f428d2c9ece9f65d644eec5e14c3456bd472171db5a6f0d60 |
