# JAKA 机器人遥操作与模仿学习系统

<p align="center">Quest 遥操作 · 臂手协同控制 · 双视角示范采集 · ACT 策略训练与真机部署</p>
<p align="center">Python · C++ · PyTorch / LeRobot · MuJoCo · Quest / XRobo</p>
<p align="center"><a href="https://waker-lin.github.io/jaka-teleop/">打开统一演示页</a></p>
<p align="center"><a href="#真机演示">演示</a> · <a href="#系统链路">系统链路</a> · <a href="#数据与训练">数据与训练</a> · <a href="#快速开始">快速开始</a> · <a href="#代码与文档">代码与文档</a></p>

面向 JAKA Mini 2 机械臂、DH 平行夹爪与 Inspire RH56DFX 灵巧手，贯通人类遥操作示范、双视角数据采集、ACT 策略训练与真机闭环执行。系统将 Quest 位姿、按键和手部骨架转换为机器人目标，记录实测状态与已接受动作，学习并执行抓取、搬运、放置与松手撤离。

## 真机演示

以下为 ACT 模型自主执行片段，均以 **4 倍速** 展示；点击动图可打开对应 MP4。

### DH 夹爪：抓取与盒内放置

工作台与腕部双视角记录接近、抓取、搬运、放置及松爪撤离。

<p align="center"><a href="dh/media/readme/act-demo-01-4x.mp4"><img src="dh/media/readme/act-demo-01-4x.gif" alt="DH夹爪ACT自主抓取、放置与松爪撤离，4倍速" width="100%"></a></p>

[DH 项目与更多演示](dh/README.md) · [真机部署调试与视频对照](dh/docs/DH_DEBUGGING.md)

### RH56 灵巧手：多指包络与臂手协同

机械臂与六个手部主动通道联合执行瓶体抓取、搬运、平台放置与松手。

<p align="center"><a href="rh56/media/demos/bottle-transfer-c-4x.mp4"><img src="rh56/media/demos/bottle-transfer-c-4x.gif" alt="RH56灵巧手ACT自主抓瓶、搬运与松手，4倍速" width="100%"></a></p>

[RH56 项目与更多演示](rh56/README.md) · [臂手协同与控制实现](rh56/docs/RH56_ARCHITECTURE.md)

## 系统链路

```mermaid
flowchart LR
    Quest["Quest 位姿、按键与手部骨架"] --> Teleop["位姿映射与手部重定向"]
    Teleop --> Runtime["JAKA ServoJ 与末端驱动"]
    Runtime --> State["实测反馈与已接受动作"]
    Cameras["工作台／腕部 RGB"] --> Dataset["因果对齐与示范质检"]
    State --> Dataset
    Dataset --> Train["ACT 训练与验证"]
    Train --> Policy["异步推理与动作时间融合"]
    Cameras --> Policy
    State --> Policy
    Policy --> Runtime
```

- **Quest 遥操作与手部重定向**：接入控制器 6DoF 位姿、Grip／Trigger 和 21 点手骨架；通过相对 SE(3) 映射、One Euro 滤波与连续 IK 生成机械臂目标，以掌局部坐标、尺度归一化和拇指耦合映射生成六通道手部目标。
- **原生控制与异步末端通信**：JAKA 线程按 8 ms 周期执行 ServoJ；控制器健康监控、DH／RH56 通信及反馈记录独立调度，Clutch、HOLD、新鲜度与可行性检查管理接管和输出状态。
- **可追溯示范数据**：双 RGB、实测状态和已接受动作保留来源时间，在主机单调时钟下进行因果匹配；结合视频审核、数值与索引检查、轨迹划分和训练集归一化，导出 HDF5／LeRobot 训练视图。
- **模仿学习与闭环部署**：ACT 联合预测机械臂与末端动作片段；独立模型进程提供最新预测，执行端按动作时间轴消费、融合重叠计划并转换为设备命令，关联观测年龄、动作来源与原生控制时序。

## 数据与训练

| 数据集 | 示范轨迹 | 同步样本 | 状态／动作维度 | 视觉输入 |
|---|---:|---:|---:|---|
| [DH clean58](dh/docs/DH_DATASET.md) | 58 | 44,223 | 7／7 | workspace＋wrist RGB |
| [RH56 瓶体抓放](rh56/docs/RH56_DATASET.md) | 52 | 33,111 | 12／12 | workspace＋wrist RGB |

数据按 30 Hz 采样槽位组织，状态记录实测位置，动作记录机械臂与末端的绝对目标；训练窗口遵循轨迹边界，归一化统计来自训练划分。

ACT 使用双视角图像骨干与 Transformer 预测动作序列。DH 的两轮实验均完成 **100,000 次更新**，分别选用 60k 和 50k 检查点；训练曲线、验证指标与配置见 [ACT 结果记录](dh/results/act7/README.md)。RH56 的臂手联合策略、训练配置与部署接口见 [ACT 训练与执行](rh56/training/act/README.md)。

[DH 训练与执行代码](dh/experiments/act7/) · [RH56 ACT 训练入口](rh56/training/act/) · [OpenPI 数据与模型适配](rh56/training/pi05/)

## 快速开始

```bash
git clone --recurse-submodules https://github.com/waker-lin/jaka-teleop.git
cd jaka-teleop
```

进入需要使用的子项目，在其目录中安装依赖和运行命令。两套实现各自使用独立的 Python 环境：

```bash
cd dh  # 使用灵巧手时改为 cd rh56
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

[DH 设备配置与采集](dh/docs/DH_REPRODUCTION.md) · [RH56 仿真、训练与部署](rh56/docs/RH56_REPRODUCTION.md)

## 代码与文档

```text
jaka-teleop/
├── dh/       # 平行夹爪遥操作、数据采集、ACT训练与真机执行
├── rh56/     # 手部重定向、灵巧手驱动、臂手联合学习与执行
└── README.md
```

| 入口 | DH | RH56 |
|---|---|---|
| 项目与运行指南 | [项目首页](dh/README.md) · [安装与复现](dh/docs/DH_REPRODUCTION.md) | [项目首页](rh56/README.md) · [安装与复现](rh56/docs/RH56_REPRODUCTION.md) |
| 输入与遥操作 | [Quest／XRobo 输入](dh/src/motion_input/) · [控制会话](dh/src/teleoperation/) | [Quest 输入](rh56/src/motion_input/) · [手部重定向](rh56/src/quest_jaka_sim/) |
| 末端控制 | [DH 夹爪控制](dh/src/dh_gripper/) | [RH56 驱动与反馈控制](rh56/src/rh56_driver/) |
| 机械臂控制 | [原生 ServoJ 与重采样](dh/native/jaka_servo_worker/) | [原生控制工作线程](rh56/native/jaka_servo_worker/) |
| 数据与学习 | [数据采集](dh/src/episode_dataset/) · [ACT 实验](dh/experiments/act7/) | [数据处理](rh56/src/episode_dataset/) · [模型训练](rh56/training/) |
| 工程与调试 | [硬件接入](dh/docs/DH_ENGINEERING.md) · [部署调试](dh/docs/DH_DEBUGGING.md) | [硬件接入](rh56/docs/RH56_ENGINEERING.md) · [源码导航](rh56/docs/RH56_SOURCE_MAP.md) |

[DH 文档导航](dh/docs/README.md) · [RH56 文档导航](rh56/docs/README.md)
