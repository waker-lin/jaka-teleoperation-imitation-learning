# JAKA EDG 关节执行

本目录将上游已接受的 J1～J6 绝对关节目标转换为 EDG 关节指令。目标生成层完成参考映射、滤波、连续 IK 与可行性检查；原生执行层负责 IPC 接收、时间重采样、输出边界、EDG 状态读取和运行指标。RH56 六通道手部目标由[灵巧手驱动](../../src/rh56_driver/)独立处理。

关节输出使用 JAKA SDK 的 `edg_servo_j(&value, ABS, step_num)`；EDG 状态通过 `edg_get_stat()` 读取。文件夹名称 `jaka_servo_worker` 对应这一原生执行模块。

## 1. 从已接受目标到进程通信

[AcceptedArmTarget](../../src/teleoperation/accepted_target.py)记录经过上游检查的六关节目标，以及输入序号、生成时间、参考代次和 IK 诊断。输出适配器沿同一关节顺序组包，原生关节目标路径直接消费 J1～J6 的弧度值。

$$
q_n^{\mathrm{target}}=
\begin{bmatrix}q_{n,1}&q_{n,2}&q_{n,3}&q_{n,4}&q_{n,5}&q_{n,6}\end{bmatrix}^{\mathsf T},
\qquad q_n^{\mathrm{target}}\in\mathbb R^6.
$$

目标经非阻塞 Unix 数据报进入 `TargetSocket`。接收器检查消息类型、版本、CRC、有限值、时间顺序和递增序号；排空当前待收数据报时保留最新有效报文，旧目标由更新的序列替代。

| 报文字段 | 含义 |
| --- | --- |
| `kind` | `JOINT_POSITION`、`HEARTBEAT`、`HOLD_CURRENT` 或 `STOP` |
| `sequence` | 进程通信序号，用于去重和排序 |
| `payload[:6]` | 绝对 J1～J6 目标，单位 rad |
| `local_receive_ns` | 主机输入接收时间 |
| `processing_ns` | 已接受目标生成时间，对应重采样的目标时间基准 |
| `dispatch_ns` | 输出适配器发送时间，用于命令流年龄检查 |
| `ALLOW_MOTION` | 与当前关节执行模式匹配的输出授权 |

同一个 `AcceptedArmTarget` 可以交给仿真与 JAKA 输出适配器。人手到 TCP 的相对变换、One Euro 滤波及连续 IK 位于上游[目标生成层](../../docs/RH56_ARCHITECTURE.md#位姿映射滤波与连续ik)，关节目标进入此接口后保持统一的数值与来源语义。

源码：[关节目标编码](../../src/teleoperation/wire.py#L130) · [Quest 输出适配器](../../src/teleoperation/jaka/quest_adapter.py) · [TargetSocket](main.cpp#L1818)

## 2. EDG 会话与启动参考

会话依次完成 SDK 登录、控制器状态与工具／用户坐标检查，然后启用 EDG 与跟随模式。启用后重新读取关节状态，将这一状态作为保持位置和重采样起点。

| 阶段 | SDK / 模块 | 作用 |
| --- | --- | --- |
| 连接与状态检查 | `login_in`、`get_robot_status_simple` | 确认连接、控制器错误、上电与使能状态 |
| 坐标与设备检查 | `get_tool_id`、`get_user_frame_id`、急停／碰撞查询 | 核对当前控制上下文 |
| 启用 EDG | `edg_init(TRUE, state_ip)` | 建立 EDG 会话 |
| 启用跟随 | `servo_move_enable(TRUE)`、`is_in_servomove` | 确认跟随模式已进入 |
| 建立保持参考 | `edg_get_stat` → `jointVal` | 取得启用后的实测六关节位置 |
| 关节指令 | `edg_servo_j(..., ABS, step_num)` | 写入六轴绝对关节目标 |

设进入 EDG 后读取的关节状态为 $q^{\mathrm{hold}}$，首个外部目标需与该参考满足启动对齐阈值：

$$
\max_{j\in\{1,\ldots,6\}}
\left|q_{1,j}^{\mathrm{target}}-q_j^{\mathrm{hold}}\right|
\le\varepsilon_{\mathrm{startup}}.
$$

等待上游参考就绪期间，重采样器保持这组实测位置。状态回传中的 `STARTUP_REFERENCE_READY` 将该保持参考交给上游会话，供首次接管建立一致的机器人参考。

源码：[RealBackend 与 EDG 接口](main.cpp#L1614) · [启用后的保持参考](main.cpp#L2523) · [首目标对齐](main.cpp#L2793) · [启动状态回传](main.cpp#L3210)

## 3. 最新目标与分段线性重采样

<p align="center"><a href="https://numpy.org/doc/stable/reference/generated/numpy.interp.html"><img src="https://numpy.org/doc/stable/_images/numpy-interp-1_00_00.png" width="485" alt="NumPy 官方文档的一维分段线性插值示例"></a></p>

图：NumPy 官方文档的一维分段线性插值示例，[来源与原图](https://numpy.org/doc/stable/reference/generated/numpy.interp.html)。本项目在 C++ 中逐关节计算线段，段长和替换时的起点由目标来源时间与最后发出位置确定。

策略查询和遥操作目标不必与 EDG 指令周期同频。[JointServoResampler](joint_servo_resampler.hpp#L135)采用因果的“最新目的地＋分段线性”重采样：新目的地到达时，从最近一次实际输出位置建立新段；段持续时间取相邻已接受目标的生成时间差。

令第 $n$ 个目标的生成时间为 $\sigma_n$，最近一次已提交输出的时刻与位置为 $t_k,q_k$，则新段为：

$$
T_n=\sigma_n-\sigma_{n-1},\qquad
t_n^{\mathrm{start}}=t_k,\qquad
q_n^{\mathrm{start}}=q_k.
$$

$$
\alpha_n(t)=\min\left(1,\max\left(0,
\frac{t-t_n^{\mathrm{start}}}{T_n}\right)\right),
\qquad
q^{\mathrm{pwl}}(t)=q_n^{\mathrm{start}}
+\alpha_n(t)\left(q_n^{\mathrm{target}}-q_n^{\mathrm{start}}\right).
$$

首次目标以及显式保持后的重新接管，使用一个配置周期作为起始段时长。后续目标的时间与序号必须严格递增。目的地在旧段完成前更新时，新段衔接最近已输出点；目标到达后保持终点，直到收到更新目标。

| 情形 | 重采样处理 |
| --- | --- |
| 首个合法目标 | 从当前已输出位置建立一周期段 |
| 新目标替换活动段 | 从最近已输出点切换到新目的地 |
| 段到达终点 | 固定输出该终点，记录终点延迟 |
| 显式 `HOLD_CURRENT` | 以最近已输出位置重建保持状态 |
| 经输出过渡整形 | 提交实际选中点，再从该点继续跟踪当前目的地 |

正常轨迹在配置的绝对截止时刻上求值；恢复一次可处理的迟唤醒时，以当前时刻求值并重设截止时间，跳过已过期的历史 tick。

源码：[初始化与接收目标](joint_servo_resampler.hpp#L146) · [PWL 求值](joint_servo_resampler.hpp#L224) · [输出提交](joint_servo_resampler.hpp#L256) · [控制循环求值时刻](main.cpp#L2913)

## 4. 输出导数与过渡整形

原生边界从相邻实际指令位置和主机命令时间重建速度、加速度和 jerk。对每个关节，令 $\Delta t_k$ 为相邻命令时刻间隔：

$$
v_k=\frac{q_k-q_{k-1}}{\Delta t_k},\qquad
a_k=\frac{v_k-v_{k-1}}{\Delta t_k},\qquad
j_k=\frac{a_k-a_{k-1}}{\Delta t_k}.
$$

启用 `recover_output_acceleration_transition` 时，PWL 候选点触及配置的输出速度、加速度或 jerk 边界后，过渡整形器从上一已输出的位置、速度与加速度生成下一点。设候选位置为 $q_k^{\mathrm{pwl}}$，整形目标边界为 $A_c,J_c$，则：

$$
\omega=\frac{J_c}{A_c},\qquad
a_k^{\mathrm{des}}=\omega^2\left(q_k^{\mathrm{pwl}}-q_{k-1}\right)
-2\omega v_{k-1}.
$$

用 $C(x;l,h)=\min(h,\max(l,x))$ 表示区间截断：

$$
\widetilde a_k=C\left(a_k^{\mathrm{des}};
a_{k-1}-J_c\Delta t_k,\ a_{k-1}+J_c\Delta t_k\right),
\qquad
a_k=C(\widetilde a_k;-A_c,A_c).
$$

$$
v_k=v_{k-1}+a_k\Delta t_k,\qquad
q_k=q_{k-1}+v_k\Delta t_k.
$$

位置误差项引导轨迹接近目的地，速度项提供阻尼；加速度与 jerk 截断管理段替换处的过渡。整形目标在配置边界内预留数值余量，最终点再次经过输出边界检查后交给 EDG。未触发整形的候选沿原 PWL 输出。

执行记录同时保留 PWL 候选、实际输出、当前目的地和实测关节，可分别分析模型目标变化、原生过渡调整与机械臂跟随误差。

源码：[有限差分与输出检查](main.cpp#L655) · [过渡整形公式](joint_servo_resampler.hpp#L78) · [整形后的重采样续接](joint_servo_resampler.hpp#L269) · [控制循环中的选择与下发](main.cpp#L2923)

## 5. 周期、反馈与调度

EDG 步数参数与主机指令周期使用同一配置：

$$
\Delta_{\mathrm{EDG}}=\mathrm{step\_num}\times8\ \mathrm{ms},
\qquad
f_{\mathrm{configured}}=\frac{1}{\Delta_{\mathrm{EDG}}}.
$$

`step_num=1` 对应配置周期 8 ms、配置频率 125 Hz。控制循环使用 `CLOCK_MONOTONIC` 与绝对时间 `clock_nanosleep` 调度；实际周期、唤醒延迟和完成迟到由运行指标分别记录。

| 任务 | 实际调度位置 | 记录与用途 |
| --- | --- | --- |
| EDG 关节状态 | 控制循环内 `edg_get_stat` | 更新实测关节、跟随差及状态回传 |
| 关节指令 | 控制循环内 `edg_servo_j` | 输出重采样／整形后的六轴目标 |
| 控制器健康查询 | 启用监控选项时，在控制循环内每两个控制周期查询一次 | 正常路径读取简化控制器状态；异常时补充急停／碰撞分类 |
| 主机系统快照 | 独立 `BoundarySystemObserver` 线程 | 读取 CPU、IRQ、压力、频率与温度等主机上下文 |
| 状态 IPC | 每 `status_every_cycles` 个周期发送 | 回传工作线程状态、关节、序号与主机读写时间 |
| JSON／JSONL 序列化 | 控制循环结束并恢复普通调度后 | 保存指标、输出点与逐周期遥测 |

后端连接与 EDG 初始化先完成，再对命令循环线程应用配置的 CPU 亲和性与调度优先级；SDK 创建的内部线程继承初始化阶段的非专用 CPU 亲和性。系统快照通过非阻塞请求通知观察线程，控制循环内保留轻量样本，退出后集中序列化。

关节观测的主机时间表示 SDK 读取完成时刻。`WorkerStatusPacket` 分别保存工作线程时间、命令完成时间和观测完成时间，连接上游的状态新鲜度检查及数据记录。

源码：[控制周期配置](main.cpp#L150) · [控制线程启动与绝对调度](main.cpp#L2548) · [EDG 读取与健康查询](main.cpp#L2864) · [系统快照线程](main.cpp#L1247) · [遥测保存](main.cpp#L3242)

## 6. 保持、心跳与退出

`HEARTBEAT` 表示目标生成进程仍在运行，允许上游在输入保持或目标拒绝期间持续报告控制状态；它更新命令流存活时间，保留最后合法目标的重采样终点。目标生成时间和生产者心跳时间因此分别记录。

$$
\mathrm{age}_{\mathrm{stream}}=t_{\mathrm{now}}-t_{\mathrm{last\ dispatch}},
\qquad
\mathrm{age}_{\mathrm{target}}=t_{\mathrm{now}}-t_{\mathrm{last\ target\ dispatch}}.
$$

| 事件 | 关节目标路径的处理 |
| --- | --- |
| `HOLD_CURRENT` | 锁存最近已输出位置；过渡期间回报制动，满足到位与静止条件后回报停止就绪 |
| 新鲜 `HEARTBEAT` | 维持生产者存活，不向重采样器提交虚构的新目标 |
| 命令流到达 `hold_ns` | `JointTeleop` 进入停止路径，记录 `command_stream_timeout` |
| `STOP` 或会话时长结束 | 结束关节指令循环，进入清理 |
| 无效报文、SDK 错误、健康异常 | 保存终止原因并退出输出路径 |
| 持续跟随越界、时序超限、无进展保持超限 | 记录对应故障、来源时间和配置边界 |

输入保持和重新接管的姿态参考由[共享会话](../../src/quest_jaka_sim/smooth_session.py)管理。原生退出阶段依次关闭目标接收、结束跟随模式、退出 EDG 与 SDK 登录，最后回传终止状态并保存运行记录。

源码：[心跳、保持与命令流年龄](main.cpp#L2702) · [超时分支](main.cpp#L2843) · [输出无进展跟踪](main.cpp#L906) · [跟随误差检查](main.cpp#L2962) · [EDG 清理](main.cpp#L1792)

## 7. 如何阅读时序与跟随指标

| 指标 | 对应问题 |
| --- | --- |
| `actual_cycle_period`、`wake_lateness` | 指令循环是否按配置周期唤醒，是否出现调度延迟 |
| `state_read_duration`、`command_write_duration` | EDG 关节读取与指令调用各占用多久 |
| `sdk_call_duration` | 关节读取与指令写入耗时之和；控制器健康查询的耗时同时体现在实际周期中 |
| `producer_heartbeat_age`、`accepted_target_age` | 进程仍存活与真实关节目标是否更新分别处于什么状态 |
| `resampler_preemptions`、`resampler_destination_switches` | 目的地如何更新，旧段是否被新目标替换 |
| `resampler_transition_limited_points` | 输出过渡整形参与了多少个点 |
| `maximum_tracking_difference_rad` | 已下发关节与实测关节之间的最大差值 |
| `final_resampler_endpoint_error_rad` | 最后输出点与最后接受目的地之间的差值 |
| `missed_deadlines`、`hard_timing_misses` | 完成截止与硬时序边界的触发情况 |

时间类统计包含纳秒值的最小、最大、平均及分位数；逐周期遥测可定位到输入序号、重采样来源、输出候选、实际关节与控制器状态。`accepted_targets` 是原生接受的 IPC 报文计数，真实关节目标的对应关系沿重采样序号追踪。

源码：[逐周期记录](main.cpp#L1376) · [指标汇总](main.cpp#L2119) · [时间统计字段](main.cpp#L2337)

## 文件与构建

| 文件 | 职责 |
| --- | --- |
| [main.cpp](main.cpp) | EDG 后端、IPC、控制循环、输出边界、状态与指标 |
| [joint_servo_resampler.hpp](joint_servo_resampler.hpp) | 最新目的地 PWL 重采样与输出过渡整形 |
| [resampler_c_api.h](resampler_c_api.h) / [resampler_c_api.cpp](resampler_c_api.cpp) | 供离线与仿真侧调用的便携 C ABI |
| [CMakeLists.txt](CMakeLists.txt) | C++17 构建、JAKA SDK 与 CPU 架构选择 |

在 `rh56/` 下构建：

```bash
cmake -S native/jaka_servo_worker -B build/jaka_servo_worker
cmake --build build/jaka_servo_worker -j
```

Linux 工作线程链接本机 JAKA SDK v2.2.7；CMake 按 aarch64／x86_64 选择库目录，便携重采样库可单独构建。设备与 SDK 路径见[安装和构建说明](../../docs/RH56_REPRODUCTION.md#jaka-sdk与原生线程)。

[Quest 输入与手部重定向](../../src/motion_input/) · [RH56 六通道控制](../../src/rh56_driver/) · [系统控制架构](../../docs/RH56_ARCHITECTURE.md) · [机械臂接入说明](../../docs/RH56_ENGINEERING.md#jaka-control)
