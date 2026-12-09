# JAKA–DH 系统架构

![系统数据流](../media/readme/system-architecture.png)

控制链路连接Quest输入、目标生成与JAKA／DH输出；数据链路连接双相机、状态、动作与训练样本；策略链路连接ACT预测、绝对时间选择和设备执行。各链路保留来源时间与运行记录，按统一会话组织。

## Quest、Unity协议与XRobo接收

Quest3提供Touch控制器6DoF位姿、头部位姿、Grip和Trigger输入。接收层支持Quest／Unity数据报接口与XRobo原生回调接口；DH采集入口通过XRobo接收进程接入共享运动输入模型。

SDK回调记录主机接收时间、序列和载荷，经有界IPC送入会话。输入适配层检查追踪、会话代次、序列和新鲜度，将位姿与按键转换为目标生成层使用的观测。

实现：[输入模块](../src/motion_input/)、[XRobo接收进程](../src/motion_input/xrobo_process.py)、[会话输入适配](../src/quest_jaka_sim/xrobo_input.py)。

<a id="continuous-control"></a>
## 相对SE(3)、One Euro滤波与连续IK

接管时记录控制器参考、机器人TCP参考和头部水平朝向。当前输入相对参考形成刚体运动：

```text
ΔT_input = inverse(T_input_reference) × T_input_current
```

平移转换到锁存水平坐标系，再通过配置坐标基映射到机器人基坐标系；旋转按工具局部的坐标对应关系与TCP参考组合。位置与四元数姿态采用One Euro滤波，随运动速度调整截止频率，在低速稳定性与运动响应之间连续调整。

连续IK沿当前／上一已接受关节解求解目标，结合关节限位、分支连续性和奇异性相关约束；会话层执行碰撞与输出可行性检查，生成不可变 `AcceptedArmTarget`。仿真与JAKA适配器消费同一关节目标，原生端完成重采样、EDG 关节伺服与反馈回传。

实现：[位姿映射](../src/quest_jaka_sim/precision_mapping.py)、[滤波与SE(3)](../src/quest_jaka_sim/se3.py)、[连续IK](../src/jaka_driver_adapter/palm_target_ik.py)、[接受目标](../src/teleoperation/accepted_target.py)。


### 坐标映射的计算形式

令 $T^W_{H_0}$ 为接管时的输入位姿，$T^W_H$ 为当前位姿，$T^B_{E_0}$ 为机器人 TCP 参考。输入的局部相对运动为：

$$
\Delta T=(T^W_{H_0})^{-1}T^W_H
=\begin{bmatrix}\Delta R&\Delta p\\0&1\end{bmatrix}.
$$

位置增量先进入接管时锁存的水平坐标系，再映射到机器人基坐标系；工具局部旋转按固定坐标对应关系变换：

$$
p^B_E=p^B_{E_0}+C_p\,\mathrm{diag}(s)\,R^L_{H_0}\Delta p,
\qquad
R^B_E=R^B_{E_0}\,C_R\Delta R C_R^\top.
$$

其中 $R^L_{H_0}$ 将参考输入局部向量转换到锁存的水平坐标系，$C_p$ 是水平系到机器人基系的配置基变换，$s$ 是分轴平移增益，$C_R$ 是工具局部旋转对应关系。上式对应 `tool_local` 旋转模式；其他旋转模式在同一映射器中显式选择。位置采用基坐标系增量相加，姿态采用工具局部旋转复合。

### 按时间戳自适应滤波

<p align="center"><a href="https://gery.casiez.net/1euro/"><img src="https://gery.casiez.net/1euro/1euroAlgorithm.png" width="450" alt="One Euro Filter 作者的速度自适应低通算法原图"></a></p>

图：Casiez、Roussel、Vogel，CHI 2012，One Euro Filter 算法原图。[作者项目页](https://gery.casiez.net/1euro/) · [开源实现](https://github.com/casiez/OneEuroFilter)。

位置滤波由已平滑的速度估计 $\widehat{\dot p}_t$ 调整截止频率：

$$
f_c=f_{\min}+\beta\|\widehat{\dot p}_t\|,
\qquad
\alpha_t=\frac{1}{1+(2\pi f_c\Delta t)^{-1}},
\qquad
\hat p_t=(1-\alpha_t)\hat p_{t-1}+\alpha_t p_t.
$$

姿态先统一四元数符号，再由相邻姿态的旋转向量估计角速度，以同一截止频率机制进行最短路径 SLERP。低速时平滑微小抖动，快速运动时增大响应；Clutch 重建参考时同步重置滤波状态。

## Clutch、HOLD与Watchdog

Grip驱动机械臂离合。释放时保持当前控制状态，重新接管时要求释放后按下，以当前输入和机器人状态建立参考。输入过期或追踪中断进入HOLD；恢复过程重新检查输入连续性与接管条件。

原生线程监控目标、生产者心跳和控制器状态，按运行配置处理命令失联与时序异常。关节重采样、健康监控和DH通信分别运行，目标来源、反馈与控制周期统计写入会话日志。

实现：[共享会话](../src/quest_jaka_sim/smooth_session.py)、[离合状态](../src/quest_jaka_sim/clutch.py)、[原生控制](../native/jaka_servo_worker/)。

## DH目标与同会话通信

Trigger采用0.8／0.2双阈值生成闭合／张开意图，并结合Grip、机械臂离合与输入状态授权输出。目标附带输入来源对应的有效期，经Unix数据报进入原生 `AsyncDhOutput`。

DH线程保留最新请求，对变化的0／1000目标限频写入JAKA末端RS485，同时查询初始化、夹持状态和位置缓存。查询完成时刻与写入结果进入采集记录，构成state7／action7的夹爪维度。

实现：[夹爪控制流程](../src/dh_gripper/README.md#控制流程)、[输入门控](../tools/dh_xrobo_trigger.py)、[原生会话](../native/jaka_servo_worker/)。

## 双相机、因果匹配与数据质检

工作台和腕部相机分别在子进程启动，图像通过共享内存环发布。消费者复制图像并核对发布版本，视频保留源帧，样本记录保存角色、帧号和来源时间。

数据模块在30 Hz槽位上选择该时刻已可用的图像、实测关节、接受目标、DH查询和写入事件。导出检查维度、有限值、因果顺序、新鲜度、视频与样本匹配；训练验证按episode划分，归一化统计仅来自训练集。

clean58包含58段示范、44,223个样本，48段训练／10段验证。state7为六轴实测关节＋DH缓存位置，action7为已接受六轴目标＋成功下发DH目标。

实现：[相机进程与共享内存](../src/episode_dataset/process_runtime.py)、[采集对齐](../src/episode_dataset/dh_collection.py)、[DH状态](../src/episode_dataset/dh_state.py)、[导出入口](../tools/prepare_dh_session.py)。数据字段见[双视角示范数据](DH_DATASET.md)。

## ACT训练与观测契约

![ACT 官方网络结构：CVAE 编码器与动作片段策略](https://tonyzhaozh.github.io/aloha/resources/algo.png)

图：ACT 官方项目页的原始网络图，左侧为训练时的 CVAE 编码器，右侧为条件动作策略。[来源：Zhao et al., RSS 2023](https://tonyzhaozh.github.io/aloha/)。



双视角RGB经ResNet18编码，与state7共同作为ACT条件。训练时以CVAE建模示范动作片段，联合优化重建项与KL项，预测60步action7。图像使用ImageNet统计，状态和动作使用训练集均值与标准差，动作窗口在当前episode边界内构造并附padding mask。

推理沿相同图像角色、尺寸和状态顺序构建观测，恢复动作量纲后进入输出边界。训练、检查点和评估入口见[ACT实验说明](../experiments/act7/README.md)。

<a id="异步推理与动作时间轴"></a>
## 异步推理与动作时间轴

观测快照经 `latest.npz`原子发布，GPU模型进程消费新观测、预测完整60×7动作，并发布 `prediction_latest.json`。控制端独立运行30 Hz动作时钟，原生线程按8 ms周期处理关节输出，DH线程负责夹爪交易。

绝对时间执行器以观测源时间建立动作tick，查询q的第h步对应 `query_tick(q)+h`；当前tick仅选择覆盖该时刻的预测点。重叠融合使用来源序号权重 `exp(-κ × ordinal)`；连续chunk模式沿活动预测推进，再以smootherstep交接新旧轨迹。

执行端检查当前模型观测年龄、60×7形状、有限值与关节范围；第7维投影到0～1，以0.5阈值解码为闭合／张开目标。原生端核对命令有效期和运行状态。记录同时保存观测时间、原始预测、使用horizon、融合贡献、投影值、总线目标与实测关节。

实现：[观测快照](../experiments/act7/dh-act7-temporal-v4-20261204/shadow_tap.py)、[模型进程](../experiments/act7/dh-act7-temporal-v4-20261204/shadow_model.py)、[执行会话](../experiments/act7/dh-act7-temporal-v4-20261204/act_dh_physical_rollout.py)、[时间融合](../experiments/act7/dh-act7-temporal-v4-20261204/temporal_policy.py)、[动作边界](../experiments/act7/dh-act7-temporal-v4-20261204/dh_act_boundary.py)。


### 同一执行时刻的候选融合

查询 $q$ 预测动作片段 $\hat A^{(q)}$，其起始绝对 tick 为 $k_q$。执行 tick $k$ 使用该查询的第 $h=k-k_q$ 步，仅保留处于预测跨度与允许年龄内的候选：

$$
\mathcal C_k=\{q\mid 0\le k-k_q<K,\ q\text{ 的来源与年龄有效}\},
\qquad
u_k=\frac{\sum_{q\in\mathcal C_k}w_q\,\hat A^{(q)}_{k-k_q}}
{\sum_{q\in\mathcal C_k}w_q}.
$$

实现按查询从旧到新排列，$w_q=\exp(-\kappa\,\mathrm{ordinal}(q))$；正系数时较早候选权重更大。时间对齐先确定各片段对当前 tick 的对应位置，融合随后组合这些候选。关节重采样与末端驱动在后续设备层运行。

## 模块导航

| 模块 | 职责 |
| --- | --- |
| [motion_input](../src/motion_input/) | Quest／XRobo接收与运动观测 |
| [quest_jaka_sim](../src/quest_jaka_sim/) | 参考映射、滤波、IK与仿真 |
| [teleoperation](../src/teleoperation/) | 接受目标、输出适配与进程通信 |
| [jaka_servo_worker](../native/jaka_servo_worker/) | 原生重采样、EDG 关节伺服与DH异步交易 |
| [dh_gripper](../src/dh_gripper/) | 寄存器协议、TIO与调试接口 |
| [episode_dataset](../src/episode_dataset/) | 相机、录制、对齐与导出 |
| [experiments/act7](../experiments/act7/) | 训练、评估和模型执行 |

[完整源码调用链](DH_SOURCE_MAP.md) · [工程接入](DH_ENGINEERING.md) · [数据格式](DH_DATASET.md)
