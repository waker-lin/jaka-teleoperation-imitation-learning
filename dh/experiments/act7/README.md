# ACT：训练、评估与模型执行

本目录按DH的7维状态动作表示组织两轮ACT训练与执行实验。

[项目动作块执行图解](#绝对时间动作消费)

## 视觉、状态与动作契约

沿官方 ACT 网络图阅读本项目接口，可依次对应四个部分：

| 网络环节 | 本项目对应 | 关键点 |
| --- | --- | --- |
| 多视角视觉编码 | workspace、wrist，各为 `3 × 480 × 640` RGB | ResNet18 提取图像特征，按相机角色保持输入顺序 |
| 状态与潜变量条件 | state7 与风格变量 $z$ | CVAE 训练后验读取示范动作；部署使用 $z=0$ |
| Transformer 动作预测 | 60 个位置查询 → `60 × 7` 动作块 | 联合预测六轴绝对关节目标与夹爪目标 |
| 部署动作消费 | 当前 tick 对应的动作候选 | 反归一化、时间对齐后进入关节与夹爪执行边界 |

策略输入为工作台／腕部双RGB和state7，输出未来60步action7。state7由六轴实测关节和DH缓存位置构成；action7由已接受六轴目标和成功下发夹爪目标构成。手臂使用rad，夹爪按0～1000原始值归一化到0～1。

训练使用LeRobot ACT、ImageNet预训练ResNet18、CVAE动作建模、KL权重10、batch16与AdamW；学习率和骨干学习率均为 `1e-5`。加载器读取同一episode内的动作窗口，尾部重复最后动作并附padding mask。

图像按RGB／CHW转换并使用ImageNet统计，状态与动作使用训练集归一化参数，标准差下限0.01。预测端恢复动作原生量纲后，再交给执行边界。

## 训练与评估

| 文件 | 用途 |
|---|---|
| train_act7.py | 首轮ACT训练 |
| start_act7_train.sh | 首轮容器训练启动 |
| train_act7_clean58.py | clean58训练 |
| start_clean58_train.sh | clean58数据检查与容器训练启动 |
| eval_act7.py | 保存检查点的离线评估 |
| run_eval_act7.sh | 评估容器启动 |
| compare_act7_baseline.py | 模型预测对照 |

## 执行与分析

| 目录 | 用途 |
|---|---|
| dh-act7-shadow | 相机观测接入、推理及模型执行入口 |
| dh-act7-executor-v2／v3／v31 | 启动、协议和夹爪适配版本 |
| dh-act7-temporal-v4-20261204 | 绝对时间动作融合和动作计划交接 |
| dh-act7-execution-sweep-20261204 | 动作执行参数对照 |
| dh-act7-visual-audit-20261204 | 双视角输入分析 |
| dh-act7-tcp-eval-20261204 | TCP误差评估 |
| dh-act7-precision-train-20261204 | 抓取精度候选训练 |
| dh-act7-grasp-v5-20261204 | 抓取阶段执行实验 |

V4入口为 `dh-act7-temporal-v4-20261204/run_trial.sh`，使用`first|second`选择模型；执行模式和融合参数由对应配置控制。每轮模型与执行配置以对应的运行记录为准。首页视频的来源、片段范围和播放速度见[展示记录](../../media/readme/presentation.json)。

## 异步观测、推理与控制

```text
相机与控制反馈
  → shadow_tap.py：双RGB、state7与来源时间
  → latest.npz：原子发布观测快照
  → shadow_model.py：GPU预处理、ACT推理、动作反归一化
  → prediction_latest.json：完整60×7片段与观测时间
  → act_dh_physical_rollout.py：30 Hz动作消费
  → 已接受关节目标 + DH开合目标
  → 原生 EDG 关节伺服与DH异步通信
```

模型进程与设备执行进程分工运行。执行端按来源时间检查预测，原生端继续管理关节重采样、心跳和控制时序；日志分别记录模型耗时、输入年龄、所用horizon、实际命令和设备反馈。

## 绝对时间动作消费

单次预测60步，在30 Hz动作时钟下对应约2秒时域。V4保留预测来源时间，将每个查询的第h步映射到其绝对执行tick；当前时刻只消费覆盖该tick的预测点。

<p align="center"><img src="../../media/technical/act-absolute-time-alignment.svg" width="680" alt="绝对时间动作块对齐：不同查询的 horizon 17、12、6 都对应当前 tick 17"></p>

图：V4 执行器的绝对时间选择示例。三个查询起点为 tick 0、5、11；执行到 tick 17 时，分别读取第 17、12、6 步，橙点指向同一目标时刻。查询间隔采用示意值，每条预测仍覆盖完整 60 步。

$$
h_q=k-k_q,\qquad 0\le h_q<60.
$$

候选先通过来源、跨度和年龄检查，再确定同一执行时刻对应的索引并组合；[加权融合公式](../../docs/DH_ARCHITECTURE.md#同一执行时刻的候选融合)集中在架构说明。模型的 60 步预测跨度与原生 8 ms 发送周期分别管理。

| 执行模式 | 机制 | 实现 |
| --- | --- | --- |
| `temporal` | 对齐同一tick的重叠预测，按来源顺序加权融合 | [temporal_policy.py](dh-act7-temporal-v4-20261204/temporal_policy.py)、[act_temporal_executor.py](dh-act7-temporal-v4-20261204/act_temporal_executor.py) |
| `chunk_commit` | 连续消费活动预测，随后以平滑过渡交接到新预测 | [chunk_policy.py](dh-act7-temporal-v4-20261204/chunk_policy.py) |

`standard`采用0～59源horizon和0.01融合系数；`short1s`采用0～29与0.1。候选按旧到新排序，权重为 `exp(-κ × ordinal)`，正系数时较旧候选权重较大。`chunk_commit`约1秒后启动交接，用400～600 ms的smootherstep平滑衔接，并按运行配置速度约束估算交接时间。

实现：[AbsoluteTimeTemporalEnsembler](dh-act7-temporal-v4-20261204/act_temporal_executor.py#L79) · [部署时间策略](dh-act7-temporal-v4-20261204/temporal_policy.py)

## 动作解码与时效

[dh_act_boundary.py](dh-act7-temporal-v4-20261204/dh_act_boundary.py)检查预测形状、有限值、关节范围与250 ms观测年龄。第7维投影到 `[0,1]` 后以0.5阈值转换为0／1000夹爪目标；原始预测、投影和总线目标分别保留。执行报文携带来源对应的截止时间，原生端核对有效期后处理输出。

启动采用实测手臂保持、夹爪张开与近期反馈确认；运行过程持续检查当前模型观测和原生状态。模型更新频率、30 Hz动作时钟、8 ms关节执行周期与DH交易由各自层级管理。

训练配置、划分和结果见 [ACT训练结果](../../results/act7/README.md)。设备环境与路径配置见 [运行指南](../../docs/DH_REPRODUCTION.md)。
