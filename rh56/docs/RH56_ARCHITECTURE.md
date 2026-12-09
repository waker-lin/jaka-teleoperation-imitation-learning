# RH56 系统架构

![系统数据流](../media/readme/system-architecture.png)

## 输入与目标生成

Quest3输入包括手腕／21点手指骨架、头部位姿、Touch控制器6DoF位姿与按键，由 `motion_input` 统一成带时间戳的观测。手臂与手部使用独立离合：手臂参考捕获、手部冻结和输入恢复保持各自状态。位姿映射、滤波、连续逆运动学和可行性检查在共享目标生成层完成，输出不可变 `AcceptedArmTarget`。

手部链路将右手21点转换到掌局部正交坐标系，对拇指横向特征使用掌宽、对捏合距离使用腕至中指根部长度进行尺度归一化；四指屈曲与拇指对掌特征生成六通道目标。捏合意图采用进入／退出阈值，连续帧利用上一帧解和受限更新保持动作连贯。模型中的被动关节由耦合关系表达，不作为额外的独立控制维度。

<a id="位姿映射滤波与连续ik"></a>
## 位姿映射、滤波与连续IK

### 相对SE(3)映射

接管时记录手部参考位姿、机器人TCP参考位姿与头部水平朝向。当前手部位姿与参考形成相对刚体变换：

```text
ΔT_hand = inverse(T_hand_reference) × T_hand_current
```

平移先转换到接管时锁存的水平坐标系，再经配置中的坐标基映射到机器人基坐标系。旋转使用手腕到RH56掌部的固定坐标对应关系做基变换，与TCP参考旋转组合。平移与旋转分别处理其坐标语义，使重新接管后的前后、左右和工具转动保持一致。

实现：[precision_mapping.py](../src/quest_jaka_sim/precision_mapping.py)。

### One Euro滤波

位置滤波器根据带时间戳的位移估计运动速度，自适应调整截止频率：低速时抑制微小抖动，速度升高时提高响应。姿态滤波器对四元数角运动使用相同的速度自适应思想，通过球面插值更新姿态。滤波状态在参考重建时重置。

主映射链路使用[se3.py](../src/quest_jaka_sim/se3.py)中的 `OneEuroVectorFilter` 与 `OneEuroQuaternionFilter`；通用处理接口位于[teleoperation/processing](../src/teleoperation/processing/)。

### 连续IK与可行性检查

目标位姿以连续逆解转换为六关节目标。求解器沿当前／上一已接受关节解进行迭代，并结合关节限位裕量、分支连续性和奇异性相关约束；会话层进一步检查碰撞与输出可行性。通过检查的结果封装为不可变 `AcceptedArmTarget`，供仿真和物理适配器共同使用。

实现：[palm_target_ik.py](../src/jaka_driver_adapter/palm_target_ik.py)、[smooth_session.py](../src/quest_jaka_sim/smooth_session.py)、[accepted_target.py](../src/teleoperation/accepted_target.py)。


### 坐标映射的计算形式

令 $T^W_{H_0}$ 为接管时的输入位姿，$T^W_H$ 为当前位姿，$T^B_{E_0}$ 为机器人 TCP 参考。输入的局部相对运动为：

$$
\Delta T=(T^W_{H_0})^{-1}T^W_H
=\begin{bmatrix}\Delta R&\Delta p\\0&1\end{bmatrix}.
$$

位置增量先进入接管时锁存的水平坐标系，再映射到机器人基坐标系；工具局部旋转按固定坐标对应关系变换：

$$
p^B_E=p^B_{E_0}+C_p\,\operatorname{diag}(s)\,R^L_{H_0}\Delta p,
\qquad
R^B_E=R^B_{E_0}\,C_R\Delta R C_R^\top.
$$

其中 $R^L_{H_0}$ 将参考输入局部向量转换到锁存的水平坐标系，$C_p$ 是水平系到机器人基系的配置基变换，$s$ 是分轴平移增益，$C_R$ 是工具局部旋转对应关系。上式对应 `tool_local` 旋转模式；其他旋转模式在同一映射器中显式选择。位置采用基坐标系增量相加，姿态采用工具局部旋转复合。

### 按时间戳自适应滤波

位置滤波由已平滑的速度估计 $\widehat{\dot p}_t$ 调整截止频率：

$$
f_c=f_{\min}+\beta\|\widehat{\dot p}_t\|,
\qquad
\alpha_t=\frac{1}{1+(2\pi f_c\Delta t)^{-1}},
\qquad
\hat p_t=(1-\alpha_t)\hat p_{t-1}+\alpha_t p_t.
$$

姿态先统一四元数符号，再由相邻姿态的旋转向量估计角速度，以同一截止频率机制进行最短路径 SLERP。低速时平滑微小抖动，快速运动时增大响应；Clutch 重建参考时同步重置滤波状态。

## Clutch、HOLD与断流恢复

手臂与手部离合独立管理。释放时停止跟随输入并保持；输入重新有效后，必须经过释放再按下，才能以当前机器人状态和输入位姿建立新的参考。这样，操作者调整站位或重新获得跟踪时，旧参考不会直接连接到新输入。

输入过期或短时断流进入HOLD。恢复窗口内维持保持与存活信息，超出窗口则进入停止路径。原生工作线程另行检查目标与生成器心跳年龄，在生产者退出或命令流失联时按运行时约定停止输出。

实现：[clutch.py](../src/quest_jaka_sim/clutch.py)、[smooth_session.py](../src/quest_jaka_sim/smooth_session.py)、[原生工作线程](../native/jaka_servo_worker/)。

## 臂手输出

JAKA与MuJoCo适配器消费同一已接受六关节目标。真机端不读取仿真 `qpos` 作为控制目标，也不再次求解逆运动学。原生工作线程负责目标重采样、ServoJ发送、状态回传和时序监控。

RH56由独立PC直连串口工作线程控制。规范通道顺序、协议寄存器顺序和MuJoCo执行器顺序在边界处显式转换。下发与各类反馈按各自频率调度，遥测写盘从控制路径移出。

## 数据与策略

![ACT 官方网络结构：CVAE 编码器与动作片段策略](https://tonyzhaozh.github.io/aloha/resources/algo.png)

图：ACT 官方项目页的原始网络图，左侧为训练时的 CVAE 编码器，右侧为条件动作策略。[来源：Zhao et al., RSS 2023](https://tonyzhaozh.github.io/aloha/)。



录制器在30 Hz槽位上选择因果可用的图像与机器人观测，同时记录源帧编号、时间戳、动作来源与质量。离线按完整任务边界划分逻辑轨迹，导出双RGB与12维状态／动作。

ACT将当前双视角图像与实测状态编码为条件，训练时用动作片段推断CVAE潜变量，联合优化动作重建与KL项；执行时产生未来动作序列，交给动作时间索引与执行适配层。60步预测跨度属于策略时间尺度，手臂控制周期和串口调度周期分别由运行时管理。

固定RH56数据版本为52条逻辑轨迹、33,111个同步样本；ACT与OpenPI数据适配沿用同一任务分段和37／15训练验证划分。OpenPI通过任务文本、视觉槽位mask和12→32→12维变换接入π0.5 LoRA配置，详见[数据语义](RH56_DATASET.md)与[OpenPI适配](../training/pi05/RUNBOOK.md)。

## 异步推理与动作时间融合

`act_physical_rollout.py`将相机读取、模型工作进程、手臂输出、RH56工作线程和异步记录组合到执行会话中，提供两种查询方式：

| 模式 | 查询与控制关系 |
| --- | --- |
| `canonical_temporal_ensemble` | 默认模式，每个控制tick查询完整动作片段，并按对应时刻选择动作 |
| `async_temporal_ensemble` | 推理线程独立查询，控制端消费已返回的、覆盖当前tick的预测 |

绝对时间执行器把查询q的第h步映射到 `query_command_tick(q) + h`，仅融合指向同一执行tick的候选。日志保留查询时间、源horizon、候选权重与使用年龄，从而核对模型预测与实际消费的对应关系。

观测年龄、策略年龄、动作维度、数值和机械臂／手部范围在相应边界检查；输出侧继续使用原生超时、反馈新鲜度和运动约束。时序统计拆分采集、预处理、推理传输、融合、下发和记录阶段，支持定位控制停顿与模型延迟。

实现：[InferenceThread与执行会话](../tools/act_physical_rollout.py)、[绝对时间融合](../src/embodiment_core/act_temporal_executor.py)、[检查点契约](../src/embodiment_core/act_contract.py)。


### 同一执行时刻的候选融合

查询 $q$ 预测动作片段 $\hat A^{(q)}$，其起始绝对 tick 为 $k_q$。执行 tick $k$ 使用该查询的第 $h=k-k_q$ 步，仅保留处于预测跨度与允许年龄内的候选：

$$
\mathcal C_k=\{q\mid 0\le k-k_q<K,\ q\text{ 的来源与年龄有效}\},
\qquad
u_k=\frac{\sum_{q\in\mathcal C_k}w_q\,\hat A^{(q)}_{k-k_q}}
{\sum_{q\in\mathcal C_k}w_q}.
$$

实现按查询从旧到新排列，$w_q=\exp(-\kappa\,\operatorname{ordinal}(q))$；正系数时较早候选权重更大。时间对齐先确定各片段对当前 tick 的对应位置，融合随后组合这些候选。关节重采样与末端驱动在后续设备层运行。

完整文件对应关系见[源码导航](RH56_SOURCE_MAP.md)。
