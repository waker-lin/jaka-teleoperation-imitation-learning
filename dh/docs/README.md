# JAKA–DH 文档

从遥操作示范到模型执行，按以下顺序使用项目：

| 环节 | 文档 | 代码入口 |
|---|---|---|
| 了解系统 | [系统架构](DH_ARCHITECTURE.md) | src/、native/ |
| 阅读完整源码 | [调用链与源码导航](DH_SOURCE_MAP.md) | 输入、控制、DH、采集、训练与模型执行 |
| 了解工程实现 | [输入、控制与采集](DH_ENGINEERING.md) | src/motion_input/、native/、src/dh_gripper/ |
| 阅读遥操作实现 | [输入、参考映射、滤波与接管](../src/teleoperation/) | src/teleoperation/、src/quest_jaka_sim/ |
| 阅读原生执行 | [EDG、重采样与健康监控](../native/jaka_servo_worker/) | native/jaka_servo_worker/ |
| 阅读夹爪实现 | [协议、门控、异步通信与反馈](../src/dh_gripper/) | src/dh_gripper/、AsyncDhOutput |
| 安装环境 | [安装与运行](DH_REPRODUCTION.md) | pyproject.toml、BUILD_STATE7_NATIVE.sh |
| 采集示范 | [采集流程](DH_REPRODUCTION.md#遥操作与采集) | scripts/collect_easy_ready.sh |
| 构建数据 | [双视角数据集](DH_DATASET.md) | src/episode_dataset/ |
| 训练策略 | [ACT实验](../experiments/act7/README.md) | train_act7.py、train_act7_clean58.py |
| 查看结果 | [训练结果](../results/act7/README.md) | results/act7/ |
| 运行模型 | [推理与执行](DH_REPRODUCTION.md#模型执行) | dh-act7-temporal-v4-20261204/ |
| 分析行为 | [调试案例](DH_DEBUGGING.md) | media/debugging/ |

[演示画廊](https://waker-lin.github.io/jaka-teleop/dh/)提供模型抓取放置、遥操作采集和调试对照的视频入口。

## 技术文档

- [设备与环境](setup/)
- [运行操作](operation/)
- [数据处理](data/)
- [控制架构](architecture/)
- [配置说明](configuration/)
- [原生控制与操作安全](safety/)

## 模型方法

[DH7 π0.5 数据转换、加载检查与 LoRA 微调](../training/pi05_dh/)
