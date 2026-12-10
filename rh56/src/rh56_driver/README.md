# RH56 六通道驱动与接触反馈

本模块连接上层六通道目标与 RH56 的 USB／RS485 接口：统一通道顺序和开合方向，将归一化目标转换为寄存器值，以独立工作线程调度命令与反馈，并用实测位置、力反馈管理接管和接触保持。

Quest 遥操作与 ACT 策略共用这条设备输出路径。人手 21 点的坐标变换、屈曲与捏合公式见 [Quest 输入与重定向](../motion_input/)；这里从重定向后的六通道目标开始说明。

## 控制流程

| 阶段 | 输入与输出 | 实现 |
| --- | --- | --- |
| 目标产生 | Quest 重定向目标，或 ACT 联合动作的后六维 | [重定向与会话](../quest_jaka_sim/)、[ACT 执行入口](../../tools/act_physical_rollout.py) |
| 最新目标与调度 | 六通道目标、提交时间、序号 → 到期串口交易 | [pc_direct_worker.py](pc_direct_worker.py) |
| 设备侧目标处理 | 实测激活、接触约束、闭合预算、单步约束 | [pc_direct_control.py](pc_direct_control.py) |
| 数值与报文转换 | 规范通道 → 标定原始值 → 协议通道顺序 | [hand_schema.py](hand_schema.py)、[serial_backend.py](serial_backend.py) |
| 反馈与记录 | 位置、力、电流、状态、错误及各自来源时间 | [pc_direct_control.py](pc_direct_control.py)、[telemetry.py](telemetry.py) |

## 1. 六个主动通道与关节耦合

<p align="center"><a href="https://correlllab.github.io/rh56dfx.html"><img src="https://correlllab.github.io/rh56dfx/pic/3d_workspace.png" width="520" alt="RH56DFX 四指耦合指尖轨迹与拇指两自由度工作空间原图"></a></p>

图：RH56DFX 的耦合指尖轨迹与拇指两自由度工作空间，Tan、Xie、Correll，2026，Figure 1。[论文与原图](https://arxiv.org/html/2603.08988v1#S1) · [开源模型与控制代码](https://github.com/correlllab/rh56_controller) · [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/)。

上层采用固定的规范顺序 `CANONICAL_HAND_ORDER`：

```text
index, middle, ring, pinky, thumb_close, thumb_lateral
```

前四个通道控制四指屈曲，后两个通道分别控制拇指屈曲与侧摆。多节手指沿机械传动耦合运动，接口以六个主动通道表达目标。MuJoCo 模型中的手部共有 12 个关节坐标，其中被动关节由主动关节的耦合关系展开。

$$
q_{\mathrm{passive}}=f(q_{\mathrm{active}}).
$$

在当前模型中，四指远端关节随相应主动关节耦合，拇指 PIP／DIP 由标定多项式关联到拇指屈曲通道。模型层负责弧度行程与被动关节展开，驱动层负责六通道寄存器通信。

<p align="center"><img src="../../media/technical/rh56-thumb-coupling.png" width="560" alt="标定表给出的拇指主动屈曲与被动关节位移关系"></p>

图中曲线由[1,001 行厂商表的标定摘要](../../assets/rh56_thumb_table_calibration.json)计算，横轴为主动屈曲相对角，纵轴为耦合关节相对位移。PIP、DIP 沿不同的非线性曲线变化，模型按标定多项式展开：

$$
q_{\mathrm{PIP}}=0.9093q+0.3869184q^2-0.1119109q^3,
\qquad
q_{\mathrm{DIP}}=1.33911q-0.6236015q^2-0.0274541q^3.
$$

公式中的角度采用弧度，图中转换为度数。这是模型关节展开关系；串口仍发送六个主动通道目标。


<p align="center"><a href="../../assets/rh56_thumb_table_calibration.json"><img src="../../media/technical/thumb-coupling.svg" width="600" alt="项目拇指耦合曲线：主动屈曲输入 0 至 40 度分别展开为 PIP 与 DIP 相对关节角"></a></p>

图：项目拇指标定多项式对应的关节耦合关系。横轴为主动屈曲输入，纵轴为 PIP／DIP 的相对关节角；图中以度表示，计算使用弧度。输入达到 40° 时，两路相对角分别约为 45.0° 和 35.6°。

两路被动关节共享同一个主动输入，采用各自的三次多项式：

$$
q_{\mathrm{PIP}}=\sum_{k=1}^{3}c_k^{\mathrm{PIP}}q_{\mathrm{close}}^k,
\qquad q_{\mathrm{DIP}}=\sum_{k=1}^{3}c_k^{\mathrm{DIP}}q_{\mathrm{close}}^k.
$$

系数来自[拇指标定表](../../assets/rh56_thumb_table_calibration.json)，曲线按 [`thumb_close_coupled_joint_positions`](../quest_jaka_sim/hand_retarget.py#L1196) 计算，用于说明模型中的机械耦合。

实现：[通道定义](hand_schema.py) · [关节展开与拇指耦合](../quest_jaka_sim/hand_retarget.py) · [模型 equality 与 actuator](../../assets/jaka_rh56.xml) · [拇指标定表](../../assets/rh56_thumb_table_calibration.json)

## 2. 通道重排、开合方向与反馈逆变换

### 规范顺序与协议顺序

串口协议按 `pinky, ring, middle, index, thumb_close, thumb_lateral` 排列。目标与反馈都按名称转换：

| 规范索引 | 通道 | 协议索引 |
| --- | --- | --- |
| 0 | index | 3 |
| 1 | middle | 2 |
| 2 | ring | 1 |
| 3 | pinky | 0 |
| 4 | thumb_close | 4 |
| 5 | thumb_lateral | 5 |

`RH56_INTERNAL_ORDER` 还定义了一种拇指优先的内部表示；实际串口边界使用配置中的 `protocol_order`。`raw_to_canonical`／`canonical_to_raw` 只重排通道，归一化和反归一化由单独函数完成。

### 归一化目标到寄存器值

令通道目标为 `u`，取值从张开端 0 到闭合端 1；每通道保存张开端、闭合端和原始安全范围。下发前按标定计算：

$$
\bar u_j=\min(1,\max(0,u_j)),
\qquad
\tilde r_j=r^{\mathrm{open}}_j+\bar u_j\bigl(r^{\mathrm{close}}_j-r^{\mathrm{open}}_j\bigr),
$$

$$
r_j=\min\!\left(r_j^{\mathrm{safe,max}},
\max\!\left(r_j^{\mathrm{safe,min}},\tilde r_j\right)\right).
$$

随后取整并在串口边界重排。当前配置的六通道均为 `raw_open=1000`、`raw_close=0`，因此有：

$$
r_j=1000(1-\bar u_j).
$$

例如，规范顺序中食指的 `u=0.25` 对应原始值 750，进入协议报文的第 4 个位置。位置反馈先恢复规范顺序，再用同一组端点反变换：

$$
m_j=\min\!\left(1,\max\!\left(0,
\frac{r_j^{\mathrm{measured}}-r_j^{\mathrm{open}}}
{r_j^{\mathrm{close}}-r_j^{\mathrm{open}}}\right)\right).
$$

这样，测得的 `ANGLE_ACT`、归一化目标与模型输出沿同一方向比较。`ANGLE_ACT` 的原始值在此表示设备位置计数；关节弧度属于模型层的表示。

实现：[重排与双向标定](hand_schema.py) · [串口读写边界](serial_backend.py) · [六通道标定配置](../../configs/hand/rh56_pc_direct_teleop.yaml)

## 3. 最新目标与命令优先调度

`RH56PcDirectWorker` 维护最新目标、提交时间和递增序号。新的请求替换待处理目标；工作线程每轮选择一个到期串口操作，优先处理到期命令，其余时间读取反馈寄存器。

| 交易 | 配置频率 | 对应信息 |
| --- | --- | --- |
| 位置目标 | 40 Hz | 六通道位置命令 |
| ANGLE | 15 Hz | 实测位置、激活与运动进展 |
| FORCE | 10 Hz | 力原始计数、接触与闭合预算 |
| CURRENT／STATUS／ERROR | 各 10 Hz | 电流、设备状态与错误 |

以上为 [PC 直连配置](../../configs/hand/rh56_pc_direct_teleop.yaml) 的调度频率。每类交易保留自己的周期与截止时间；运行统计另行记录实际下发间隔、迟到、交易耗时和反馈年龄。

令一类交易的周期为 `T`，上次截止时间为 `d`，本次结束时间为 `t`，下一截止时间推进到严格晚于当前时刻的周期点：

$$
d_{\mathrm{next}}
=d+T\max\!\left(1,\left\lfloor\frac{t-d}{T}\right\rfloor+1\right).
$$

反馈选择通常比较已到期寄存器的截止时间；同一截止时间按 `ANGLE → STATUS → ERROR → CURRENT → FORCE` 排序。`STATUS` 或 `ERROR` 超过各自警告年龄时，会在反馈选择中优先刷新。

精确重复抑制减少相同目标的重复写入；尚未达到的普通目标仍可在后续周期继续推进。实测激活是单次强制写入，完成后不重复播放旧激活目标。有界异步遥测把磁盘写入移到控制路径之外。

实现：[调度、目标邮箱与截止时间](pc_direct_worker.py) · [命令处理与重复抑制](pc_direct_control.py) · [异步遥测](telemetry.py)

## 4. 从实测手型激活控制

打开串口和激活位置输出分开进行。每次 Grip 接管时，工作线程核对反馈年龄，以新鲜 `ANGLE_ACT` 建立保持目标；真正写入前再次使用工作线程拥有的最新位置反馈。

$$
u^{\mathrm{activation}}_j=m_j^{\mathrm{latest}}.
$$

这次目标以实测手型为起点，绕过普通重复抑制与常规命令节拍，完成一次连续接管写入。接管同时重建力反馈基线，清除上一接管周期的候选接触、锁定状态和闭合预算累计量。后续请求进入正常范围、反馈资格和单步约束处理。

实现：[activate_from_measured 与写入前位置刷新](pc_direct_worker.py) · [activate 与实测目标核对](pc_direct_control.py)

## 5. 反馈限定闭合：预算与单步约束

闭合方向对应归一化目标增大。启用 `require_fresh_force_before_closure_step` 后，每个通道分别统计自最近一次 `FORCE` 更新以来，**成功写入**的正向闭合增量。

设上次成功命令为 `u`，接触处理后的请求为 `v`，本次力反馈周期的累计闭合量为 `b`，配置预算为 `B`，闭合单步上限为 `δc`，普通变化上限为 `δ`。对闭合请求：

$$
R_j=\max(0,B_j-b_j),
\qquad
\Delta u_j=\min(v_j-u_j,R_j,\delta_{c,j}).
$$

对张开请求，单次变化按普通变化上限处理：

$$
\Delta u_j=\max(v_j-u_j,-\delta),
\qquad u_j^{\mathrm{next}}=u_j+\Delta u_j.
$$

仅在串口成功写入后累计闭合量：

$$
b_j\leftarrow b_j+\max(\Delta u_j,0).
$$

新的力样本到达时重置累计量，提供下一反馈周期的闭合预算。预算耗尽且没有张开请求时，命令记为 `contact_feedback_wait`，等待反馈更新。接触预算、单步闭合量和普通变化上限是三个独立参数。

当前 PC 直连配置中，`B=0.05`、`δc=0.0125`、`δ=0.05`，分别限定每个力反馈周期的累计闭合量、一次闭合量和普通单次变化量；目标范围由 `max_close_strength` 另行管理。关闭上述闭合资格机制时，普通命令按正负两个方向的 `hand_delta_limit` 截断。

实现：[command 的预算、增量选择与成功写入累计](pc_direct_control.py) · [闭合与反馈配置](../../configs/hand/rh56_pc_direct_teleop.yaml)

## 6. 接触候选、锁定与张开解除

接触检测联合使用三个量：相对本次接管基线的力增量、目标相对实测位置的间隙，以及相邻位置反馈的闭合进展。

$$
\Delta F_j=\left|F_j-F_j^{\mathrm{base}}\right|,
\qquad g_j=u_j^{\mathrm{request}}-m_j,
\qquad \Delta m_j=m_j^{\mathrm{new}}-m_j^{\mathrm{previous}}.
$$

每次力反馈检测还要求出现新的位置反馈。进入候选与后续确认分开处理：

| 状态转换 | 源码中的条件与处理 |
| --- | --- |
| 无候选 → 临时保持 | 本次接管中已有成功闭合写入；力增量达到 `force_delta_onset`；请求与实测满足闭合间隙容差 |
| 临时保持 → 累计确认 | 力增量仍达到 `force_delta_release`，且位置进展不超过 `maximum_stall_progress` |
| 确认数达到配置值 → 接触锁定 | 维持该通道保持目标，限制后续继续闭合 |
| 候选条件消失 | 清除未锁定候选；尚未闭合的通道可低通更新无接触基线 |
| 明确张开请求 → 解除 | 解除候选／锁定，恢复张开通道输出 |

首个候选立即计算带卸载余量的保持位置：

$$
h_j=\max\!\left(0,\min(u_j^{\mathrm{last}},m_j)-r\right),
\qquad
u_j^{\mathrm{limited}}=\min(u_j^{\mathrm{request}},h_j).
$$

其中 `r` 为 `relief_margin`。常规解除条件为请求张开到保持位置以下 `release_open_delta`；保持点已接近张开端时，显式反向张开意图也可解除。普通 Grip 释放进入保持；若在保持状态检测到符合条件的受载接触，工作线程可消费一次反馈限定的卸载目标。

当前配置用两个连续候选样本锁定接触，力增量进入／确认阈值分别为 400／150，位置停滞阈值为 0.005。`FORCE_ACT` 在记录中保留设备原始计数，阈值按这一数值域配置。

实现：[contact_limited_target、接触检测与卸载目标](pc_direct_control.py) · [一次性卸载交易](pc_direct_worker.py) · [接触配置](../../configs/hand/rh56_pc_direct_teleop.yaml)

## 7. 与 12 维模仿学习接口的对应

双相机、机械臂状态和手部反馈按各自来源时间进入采集记录。六通道手部状态与目标分别拼接到 12 维观测和动作：

$$
s_t=\begin{bmatrix}q_t^{\mathrm{measured}}\\m_t^{\mathrm{hand}}\end{bmatrix}
\in\mathbb R^{12},
\qquad
a_t=\begin{bmatrix}q_t^{\mathrm{accepted}}\\u_t^{\mathrm{hand}}\end{bmatrix}
\in\mathbb R^{12}.
$$

前六维为机械臂实测关节／已接受关节目标，后六维沿规范手部顺序记录。`FORCE_ACT` 及其有效性、年龄和来源时间另行保存；标准 ACT 使用双 RGB 和 12 维状态作为条件。

部署时 ACT 预测绝对手部目标，仍由本驱动完成通道转换、调度和反馈处理。命令记录保留原始请求、接触处理后目标、单步约束后目标和实际串口写入结果，可逐层核对策略请求与设备执行。

实现：[驱动记录与 command_trace](pc_direct_control.py) · [源反馈与采样时间](pc_direct_worker.py) · [数据语义与对齐](../../docs/RH56_DATASET.md) · [ACT 训练与部署](../../training/act/README.md)

## 8. 实机调度记录

<p align="center"><img src="../../media/technical/rh56-control-latency.png" width="760" alt="RH56 独立手部实机验证：命令年龄和串口写入延迟分位数"></p>


Quest→RH56 的 60 秒独立手部验证使用 `fast40` 调度，保存 1,377 条手部遥测记录。命令调度周期为 25 ms；最新目标邮箱合并中间目标，并抑制完全重复的串口写入，因此调度频率与实际写入频率分别统计。

| 指标 | P50 | P95 | P99 | 最大值 |
| --- | ---: | ---: | ---: | ---: |
| 命令年龄（ms） | 13.715 | 26.187 | 28.480 | 29.961 |
| 串口写入延迟（ms） | 5.550 | 6.562 | 6.990 | 8.025 |

上述分位数来自报告的 `rh56_diagnostics.control` 统计窗口。报告记录实际串口写入率 15.928 Hz、完整反馈记录率 14.991 Hz；反馈读取和命令写入共享串口预算。分析时结合请求目标变化、去重次数和反馈事务，而非仅将实际写入率与 40 Hz 配置值比较。

证据：`quest_rh56_thumb_anchor_v2_validation_20260803.summary.json`，字段 `mode=quest-teleop`、`hardware_validation=operator_executed`。该轮 `jaka_sessions=0`，对应独立手部链路；原始记录保存在 RH 历史资料归档中；仓库保留[绘图所用统计摘录](../../media/technical/rh56-control-measurements.json)，便于对照图中数值。

## 源码导航

| 文件或目录 | 主要职责 |
| --- | --- |
| [hand_schema.py](hand_schema.py) | 六通道名称、内部／协议顺序、标定与双向转换 |
| [serial_backend.py](serial_backend.py) | USB／RS485 寄存器交易与规范通道边界 |
| [pc_direct_control.py](pc_direct_control.py) | 实测激活、单步约束、反馈资格、接触状态与目标记录 |
| [pc_direct_worker.py](pc_direct_worker.py) | 最新目标、命令优先、分频反馈、截止时间与运行统计 |
| [telemetry.py](telemetry.py) | 有界异步记录与写盘 |
| [Quest 输入](../motion_input/) | 21 点规范化、几何特征与重定向说明 |
| [PC 直连配置](../../configs/hand/rh56_pc_direct_teleop.yaml) | 调度频率、每通道标定和接触参数 |

[硬件接入](../../docs/RH56_ENGINEERING.md#rh56-hand) · [系统调用关系](../../docs/RH56_SOURCE_MAP.md)
