# 遥操作与采集工程

系统将 Quest 运动输入、JAKA 六轴控制、DH 夹爪和双视角视频接入同一条示范采集链路。模型训练与执行建立在这套输入适配、控制时序和数据记录基础上。

[按调用链阅读完整源码](DH_SOURCE_MAP.md)。

```mermaid
flowchart LR
    Quest[Quest 位姿与按键] --> XRobo[XRobo 主机服务]
    XRobo --> Receive[原生 SDK 接收子进程]
    Receive --> Mapping[坐标映射 · 离合 · IK]
    Mapping --> Accepted[AcceptedArmTarget]
    Accepted --> Native[JAKA 原生控制进程 · 8 ms]
    Receive --> Trigger[DH Trigger 门控]
    Trigger --> DH[同一会话的 DH 异步通信]
    Native --> Timeline[单调时间轴与状态动作记录]
    DH --> Timeline
    Cameras[工作台 / 腕部相机子进程] --> Timeline
    Timeline --> Export[视频审核 · 数据校验 · state7/action7 导出]
```

<a id="quest-input"></a>

## 1. Quest 输入与 Unity 发送端对接

[查看完整遥操作源码结构](DH_SOURCE_MAP.md#quest-teleoperation)。

输入设备为 **Meta Quest 3**，通过头部与控制器位姿、Grip和Trigger信号驱动遥操作会话。[设备资料](https://www.meta.com/quest/quest-3/buy-now/)

Unity 作为外部发送端对接；仓库内维护接收协议、输入模型、坐标转换及控制会话。输入接口分为两条路径：

| 路径 | 接口与实现 | 用途 |
|---|---|---|
| Quest / Unity 数据报 | [Quest 适配器](../src/motion_input/quest.py)、[输入协议与观察工具](motion_input/QUEST_CONTROLLER_TRANSPORT_HOST.md) | 接收 HTS 手部／头部数据和 `CTRL,v=1,...` 控制器数据，检查会话、序列、接收时间和按键状态 |
| XRobo 原生输入 | [原生接收](../src/motion_input/xrobo_native.py)、[兼容输入解析](../src/motion_input/xrobo.py)、[共享会话适配](../src/quest_jaka_sim/xrobo_input.py) | 当前 DH 采集入口使用的头部、右控制器位姿与 Grip / Trigger 输入 |

[位姿映射](../src/quest_jaka_sim/precision_mapping.py)在接管时锁存头部水平朝向、控制器参考位姿与机械臂 TCP 参考位姿，将相对 SE(3) 运动映射为机械臂目标。Quest 使用 Y 向上的世界坐标和 XYZW 四元数；水平朝向由头部前向在水平面的投影构建。平移和旋转分别经过 One Euro 滤波，再按配置中的坐标基和轴向比例转换。

[运行配置](../configs/sim/quest_xrobo_dh8.yaml)集中管理坐标基、死区、滤波参数、输入缓冲和控制频率。XRobo 适配层将右手 Grip 接入机械臂离合，将 Trigger 接入夹爪控制；断流、输入过期或连续性变化会清除旧输入并重新建立接管状态。

## 2. XRobo 服务与接收进程隔离

XRobo 主机服务负责接入设备，`libPXREARobotSDK.so` 向应用发布输入回调。[原生接收器](../src/motion_input/xrobo_native.py)通过 `PXREAInit` 注册回调，为每条事件记录主机单调时间、墙上时间、回调序号及原始载荷，并为本地服务连接设置代理排除规则。

[XRoboProcessReceiver](../src/motion_input/xrobo_process.py)使用 `spawn` 子进程承载 SDK 接收，将数据通过有界队列交给控制会话。回调接收时间在跨进程传输后继续保留；启动失败、进程退出和队列溢出均进入显式错误路径。这使 SDK 回调接收与 Python 侧映射、IK 和日志工作分开运行。

可通过 [输入观察工具](../tools/xrobo_input_observer.py)单独检查输入，通过 [XRobo 机械臂入口](../tools/quest_jaka_xrobo_arm.py)接入共享控制层。

<a id="jaka-control"></a>

## 3. JAKA 控制、接受目标与运行时序

[查看完整机械臂源码结构](DH_SOURCE_MAP.md#jaka-control)。

机械臂为 **JAKA Mini 2**。控制适配层将六轴关节目标送入原生 EDG 关节伺服工作进程，关联目标接受、关节反馈与运行时序。[设备资料](https://www.jaka.com/en_eu/productDetails/JAKA_Mini_2/)

[共享控制会话](../src/quest_jaka_sim/smooth_session.py)组织离合、参考捕获、目标映射和 IK，并记录目标可行性、Jacobian 条件及 continuation 回退结果。[AcceptedArmTarget](../src/teleoperation/accepted_target.py)是通过检查后的统一关节目标，携带输入序号、生成时间、参考代次、六轴关节值和接受诊断，供输出适配与数据采集共同使用。

[原生控制进程](../native/jaka_servo_worker/main.cpp)负责 JAKA 通信和 EDG 关节伺服 周期；[关节重采样器](../native/jaka_servo_worker/joint_servo_resampler.hpp)将上游关节目标衔接到原生发送周期。默认 `servo_step_num=1` 对应 `1 × 8 ms`，即 125 Hz。控制器健康查询在异步监控路径运行；周期、唤醒延迟、SDK 耗时、目标年龄及漏截止周期均写入运行指标。

已有一次 29.56 秒执行记录可直接查看其 [原生指标](../media/debugging/act7-posttraining-summary-20261204/vRrgl5xM/act_dh.native_metrics.json)：

| 指标 | 记录值 |
|---|---:|
| 配置控制周期 | 8 ms |
| 周期均值 | 8.000002 ms |
| 周期 P99 | 8.015447 ms |
| SDK 调用耗时 P99 | 0.294255 ms |
| 上游接受目标速率 | 29.94 Hz |
| 漏截止周期 / 硬时序超限 | 0 / 0 |
| 异步控制器健康监控 | 开启 |

该记录同时保留线程 CPU、调度策略、健康监控结果、重采样和关节跟踪统计，便于将输入、目标生成、通信和机械臂响应分别定位。

<a id="dh-gripper"></a>

## 4. DH 夹爪控制与反馈

[查看完整夹爪源码结构](DH_SOURCE_MAP.md#dh-gripper)。

夹爪型号为 **DH PGE-50-26-O-S-M1**，通过JAKA末端RS485通道接入同一控制会话，记录开合命令与控制器反馈缓存。[PGE-50-26资料](https://en.dh-robotics.com/dh_product_model/pge-50-26-en)

<p><img src="../media/hardware/dh-installed.jpg" height="280" alt="实机DH夹爪本体及白色指尖"></p>

实机夹爪本体与白色指尖。代码入口：[DH控制模块](../src/dh_gripper/) · [Quest Trigger联动](../tools/dh_xrobo_trigger.py)。

[DH 协议模块](../src/dh_gripper/protocol.py)定义 PGE 夹爪初始化、力、位置和速度寄存器及输入范围。[JAKA TIO 适配](../src/dh_gripper/tio.py)通过 SDK 接入 RS485 通道，发送二进制 Modbus 载荷，并使用进程间锁约束总线所有权。

运行时，[Trigger 门控](../tools/dh_xrobo_trigger.py)根据输入新鲜度、机械臂离合和 Grip / Trigger 状态生成夹爪目标，通过 Unix 数据报发送给同一控制会话的原生所有者。消息包含有效期，重新接管时重置门控状态。夹爪写入和反馈查询由异步路径处理，配合机械臂控制周期运行。

采集前，[反馈刷新工具](../tools/dh_feedback_refresh.cpp)准备初始化、夹持状态和位置三个输入信号。采集过程中，原生进程记录同会话的 DH 控制器反馈缓存；[state7 校验](../src/episode_dataset/dh_state.py)检查 SDK 返回值、初始化状态、位置范围、查询先后关系与查询年龄，默认要求查询完成时间距样本不超过 100 ms。反馈时间表示控制器缓存查询完成时刻，缓存位置除以 1000 后进入 `state[6]`。

## 5. 双相机与 state7/action7 采集闭环

统一启动命令为：

```bash
cd "$HOME/projects/jaka-edg8ms-capture-validated-20261126"
bash scripts/collect_easy_ready.sh
```

启动链路为 [采集脚本](../scripts/collect_easy_ready.sh) → [会话循环](../tools/collect_easy_ready.py) → [单次启动器](../scripts/run_capture_easy_ready_once.sh) → [录制协调器](../tools/quest_jaka_collect_dh_easy_ready.py) → [XRobo 机械臂与 DH 入口](../tools/quest_jaka_xrobo_arm.py)。单次启动器校验原生进程版本与哈希，并接入同会话 DH 反馈。

[采集配置](../configs/data_collection/xrobo_dh8_capture_verified.yaml)指定工作台与腕部两台相机，采集 RGB、640 × 480、30 Hz。[ProcessCamera](../src/episode_dataset/process_runtime.py)隔离相机采集，通过共享内存环传递图像；消费者复制图像并验证发布版本，避免读取已覆盖的帧。[DH 采集模块](../src/episode_dataset/dh_collection.py)将相机、机械臂遥测和夹爪事件关联到主机单调时间轴，构建当前时刻已经可用的样本。

| 训练字段 | 记录来源 |
|---|---|
| `state[:6]` | 六轴实测关节状态，单位 rad |
| `state[6]` | 经校验的 DH 控制器缓存位置 / 1000 |
| `action[:6]` | 控制链路接受的关节目标，单位 rad |
| `action[6]` | 成功下发的 DH 开合目标 / 1000 |

录制时 `r` 开始，`s` 确认成功并保存，`f` 标记失败，`q` 退出。会话先完成机械臂和相机关闭，再由 [导出工具](../tools/prepare_dh_session.py)执行七维数据校验、图像匹配和训练文件生成。视频审核结果与记录校验共同用于数据集筛选；数据组成、时间对齐和导出文件见 [双视角示范数据](DH_DATASET.md)。

## 6. 调试记录

输入、控制、夹爪和视频记录贯穿同一会话，排查问题时可对照原始输入、接受动作、实测状态、时序指标与双相机画面。

[训练与执行调试展示](https://waker-lin.github.io/jaka-teleop/dh/media/debugging/)按现象、原因、实现调整和结果组织视频对照，覆盖动作执行、时间融合、徘徊、夹爪控制和抓取精度等问题。
