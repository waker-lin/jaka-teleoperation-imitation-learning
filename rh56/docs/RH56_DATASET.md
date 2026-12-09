# RH56 数据语义与训练视图

## 观测与动作

| 字段 | 内容 |
| --- | --- |
| `observation.images.workspace` | 工作台RGB图像及源帧时间 |
| `observation.images.wrist` | 腕部RGB图像及源帧时间 |
| `observation.state` | 12维：JAKA六关节实测位置＋RH56六主动通道实测位置 |
| `action` | 12维：JAKA已接受关节目标＋RH56六通道绝对目标 |
| `observation.force` | RH56六通道 `FORCE_ACT` 原始值与有效性、年龄、来源 |

RH56后六维固定顺序为 `index, middle, ring, pinky, thumb_close, thumb_lateral`。原始协议顺序在驱动边界转换，数据视图保留原生绝对目标；六个手部主动通道与仿真模型的12个关节分别表述。标准ACT使用双RGB和12维状态；力观测保留在数据中，独立力视图通过mask表达有效性。

`state`是测量，`action`是目标。手臂动作的 `accepted`／`held_rejected` 状态与目标来源均随记录保存，便于区分正常下发和拒绝后的保持。

## 因果对齐

采集槽位以主机单调时钟排序，保留图像、手臂、手部各自的来源时间；导出时检查源时间不晚于对应样本时刻，结合新鲜度和质量标记筛选。相机源帧编号用于核对图像与记录匹配。原始行、视频和元数据保持不变，逻辑任务分段通过manifest表达。

多任务长录制分为独立逻辑轨迹，移除人工复位和任务外静止区间，保留完整接近、抓取、搬运、放置与松手。动作窗口不跨越逻辑轨迹边界；尾部重复最后动作并设置padding mask。


对采样槽位 $t_i=t_0+i/f_s$，每个数据源 $m$ 独立选择该时刻已可用的最近记录：

$$
j_m(i)=\arg\max_j\{\tau_{m,j}\mid\tau_{m,j}\le t_i\},
\qquad
\operatorname{age}_{m,i}=t_i-\tau_{m,j_m(i)}.
$$

来源年龄与对应阈值比较后写入质量标记。双视角图像沿源帧索引读取；实测状态 $s_i$ 与已接受动作 $a_i$ 分别保留，训练窗口 $A_i=[a_i,\ldots,a_{i+K-1}]$ 沿同一逻辑轨迹构造，尾部补齐位置由 padding mask 标识。

## 固定任务配置

[任务配置](../configs/training/shared/physical_bottle.yaml)固定37条训练／15条验证轨迹及源episode分配，预期训练23,802行、验证9,309行。统计量仅由训练划分计算。数据源和生成目录由该配置管理，实际导出通过validator核对。

该版本合计 **52条逻辑轨迹、33,111个同步样本**。样本对应30 Hz采样槽位，包含两台相机的图像引用及臂手状态／动作。逻辑轨迹保留源episode、裁剪区间、源帧编号和来源时间，长录制中的多次完整任务可以分别导出。

## 质量检查与LeRobot导出

| 检查 | 对应内容 |
| --- | --- |
| 结构与数值 | 12维状态／动作、有限值、必要字段和图像路径 |
| 因果与新鲜度 | 来源时间不晚于采样时刻，保留相机与控制反馈年龄 |
| 任务边界 | 完整接近至松手；剔除人工复位和任务外区间 |
| 训练窗口 | 不跨逻辑任务，尾部padding附mask |
| 划分与归一化 | 按轨迹划分，统计仅来自训练集 |
| 加载接口 | 图像键与尺寸、状态／动作顺序、预测跨度和有效样本数 |

`physical_bottle_materialization.py`写出主数据与任务manifest；`tools/lerobot_physical_bottle.py`生成ACT训练视图并验证加载器。OpenPI的派生视图由 `training/pi05/openpi_adapter.py`生成，保留相同任务与训练验证划分，并转换为固定版本OpenPI所用的LeRobot元数据格式。

配置中的通用数据窗口为16步；[LeRobot ACT配置](../configs/training/act/lerobot.json)的策略预测跨度为60步，训练加载器据此构造窗口。这两个参数属于不同层级。

命令与训练说明见[复现](RH56_REPRODUCTION.md)和[ACT](../training/act/README.md)。
