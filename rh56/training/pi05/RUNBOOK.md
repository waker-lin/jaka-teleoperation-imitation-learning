# π0.5 / OpenPI LoRA 适配与训练

面向JAKA Mini2与RH56灵巧手的瓶体抓取放置任务，将双视角RGB、臂手状态与绝对动作接入OpenPI的π0.5模型。数据转换、模型输入输出、LoRA配置、归一化、检查点和训练恢复由本模块统一组织。

![π0.5 官方模型与训练流程](https://arxiv.org/html/2504.16054v1/Figure_3.png)

图：π0.5 论文 Figure 3，展示官方预训练、后训练及连续动作专家。[来源：Physical Intelligence, 2025](https://arxiv.org/html/2504.16054v1#S4)。本项目由 `pi05_base` 接入任务示范与 LoRA 适配。

## 数据与模型接口

任务文本为 `Pick up the bottle and place it on the cardboard box.`，使用52条逻辑轨迹、33,111个同步样本，按37条训练／15条验证划分。

| 项目字段 | OpenPI接口 | 处理 |
| --- | --- | --- |
| 工作台RGB | `base_0_rgb` | 转为连续HWC、uint8 RGB |
| 腕部RGB | `left_wrist_0_rgb` | 保持相机角色映射 |
| 第三视觉槽位 | `right_wrist_0_rgb` | 零图像，`image_mask=false` |
| 12维实测状态 | `state` | 六轴关节＋六通道手部位置，进入标准padding变换 |
| 12维绝对动作 | `actions` | 沿任务边界构造16步片段，补齐至模型内部32维 |
| 任务描述 | `prompt` | 作为语言条件输入 |
| 模型输出 | `Rh56Outputs` | 截取前12维，恢复臂手绝对目标接口 |

RH56六通道顺序为 `index, middle, ring, pinky, thumb_close, thumb_lateral`。归一化统计来自训练划分。原始力反馈随源数据保存，当前模型输入由双RGB、本体状态与任务文本组成。

`openpi_adapter.py`从主数据生成LeRobot v2.0派生视图，沿用任务分段、训练验证划分和源帧对应关系。`openpi_config.py`通过 `RepackTransform`、`Rh56Inputs`、标准模型变换与 `Rh56Outputs`连接数据端与策略端。

```text
主数据与任务分段
  → LeRobot训练／验证视图
  → RepackTransform：双图像、状态、动作、任务文本
  → Rh56Inputs：视觉角色、RGB布局与mask
  → OpenPI标准变换：归一化、状态／动作padding
  → π0.5 LoRA
  → Rh56Outputs：32维输出恢复为12维绝对目标
```

## LoRA与优化配置

| 参数 | 项目配置 |
| --- | --- |
| 基础模型 | `pi05_base` |
| 后端 | 官方JAX实现 |
| 视觉语言主干变体 | `gemma_2b_lora` |
| 动作专家变体 | `gemma_300m_lora` |
| 原生状态／动作维度 | 12／12 |
| 模型内部动作宽度 | 32 |
| 动作预测跨度 | 16步 |
| batch size | 4 |
| 更新步数 | 20,000 |
| 学习率 | warmup100步，峰值 `1e-5`，余弦衰减至 `1e-6` |
| 梯度裁剪 | 1.0 |
| 检查点／日志间隔 | 100／10步 |

模型配置调用 `get_freeze_filter()` 选择冻结参数，并使用OpenPI检查点加载器初始化基础权重。数据、归一化、训练和检查点流程复用同一配置工厂，保持视觉与动作变换一致。

[模型配置](../../configs/training/pi05/physical_bottle.yaml) · [任务与划分](../../configs/training/shared/physical_bottle.yaml) · [OpenPI版本锁定](../../configs/training/pi05/openpi.lock.json)

## 运行流程

```bash
# 初始化训练依赖
git submodule update --init --recursive
training/pi05/scripts/check_openpi.sh --require-image

# 启动、查看与恢复
training/pi05/scripts/train_weekend.sh start
training/pi05/scripts/status.sh
training/pi05/scripts/train_weekend.sh resume

# 结束训练任务
training/pi05/scripts/train_weekend.sh stop
```

监督脚本组织数据manifest、视图构建、加载检查、归一化和训练阶段；runner提供模型smoke、检查点写入与恢复检查、训练和验证入口。训练容器为 `jaka-openpi:thor-cuda13`，OpenPI固定版本以只读源码挂载，项目配置和变换保留在本目录。

## 产物与恢复

输出根目录为 `outputs/training/pi05_rh56/`，其中维护派生数据视图、归一化资产、日志、状态和检查点。监督器以包含 `train_state`、`params` 和 `assets` 的完整检查点确定恢复位置，状态文件记录最新更新步、近期loss和检查点时间。

输出变换恢复到12维臂手绝对目标：前六维为JAKA关节目标，后六维为RH56主动通道目标。该约定与数据采集和机器人控制接口一致，视觉键、动作顺序与归一化资产随配置及检查点共同管理。

## 文件导航

| 文件 | 职责 |
| --- | --- |
| [config.py](config.py) | 读取任务、模型、数据与优化配置 |
| [openpi_adapter.py](openpi_adapter.py) | 任务manifest、LeRobot视图与划分 |
| [openpi_config.py](openpi_config.py) | 图像mask、12／32维变换、LoRA与优化器 |
| [scripts/openpi_runner.py](scripts/openpi_runner.py) | 归一化、模型与检查点检查、训练和验证 |
| [scripts/train_weekend.sh](scripts/train_weekend.sh) | 容器、监督状态、检查点恢复 |
| [scripts/status.sh](scripts/status.sh) | 任务状态与日志入口 |
