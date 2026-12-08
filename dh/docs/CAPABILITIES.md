# 功能与模块

| 功能 | 实现 | 输出 |
|---|---|---|
| Quest遥操作 | motion_input、teleoperation | 机械臂目标与夹爪命令 |
| 原生控制 | jaka_driver_adapter、native | JAKA命令与控制状态 |
| DH驱动 | dh_gripper | 开合目标与反馈记录 |
| 双相机采集 | vision_interface、episode_dataset | 工作台／腕部视频与时间戳 |
| 数据审核与导出 | episode_dataset | 7维状态动作、图像匹配和HDF5 |
| ACT训练 | experiments/act7 | 训练日志、归一化与策略权重 |
| 模型执行 | ACT执行器与时序融合 | 实际命令、反馈与执行视频 |
| 行为分析 | visual-audit、tcp-eval、执行回放 | 输入对照、空间误差及调试案例 |

系统架构见 [DH_ARCHITECTURE.md](DH_ARCHITECTURE.md)，操作入口见 [DH_REPRODUCTION.md](DH_REPRODUCTION.md)。
