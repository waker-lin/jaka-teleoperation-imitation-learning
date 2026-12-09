# 安装与运行

## 环境组成

| 环节 | 环境 |
|---|---|
| 控制与采集 | Python、原生JAKA工作线程、DH驱动 |
| 图像采集 | RealSense SDK与双相机配置 |
| 数据导出 | HDF5、图像处理与数据集工具 |
| ACT训练 | NVIDIA GPU、PyTorch、LeRobot ACT |

基础依赖和可选依赖组定义在 [pyproject.toml](../pyproject.toml)。JAKA SDK通过设备环境提供，原生工作线程的构建入口为 [BUILD_STATE7_NATIVE.sh](../BUILD_STATE7_NATIVE.sh)。

## 安装

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

根据使用环节安装pyproject.toml中的相机、采集或数据导出依赖组。

## 遥操作与采集

配置设备连接、Quest输入和双相机参数后，从 `dh/` 子项目目录启动：

```bash
PYTHON=/path/to/python bash scripts/collect_easy_ready.sh
```

调用链为 `scripts/collect_easy_ready.sh` → `tools/collect_easy_ready.py`。脚本通过PYTHON选择解释器，默认使用 `$HOME/.venvs/embodied-hand-lab/bin/python`。

采集流程整合设备检查、录制控制、结果确认、质量检查和训练数据导出。状态与动作字段见 [数据集说明](DH_DATASET.md)。

## ACT训练与离线评估

| 操作 | 实现 | 启动脚本 |
|---|---|---|
| 首轮训练 | train_act7.py | start_act7_train.sh |
| clean58训练 | train_act7_clean58.py | start_clean58_train.sh |
| 离线评估 | eval_act7.py | run_eval_act7.sh |

以上文件位于 [experiments/act7/](../experiments/act7/)。启动脚本使用Thor训练目录、数据挂载和容器镜像配置；部署时按目标机器设置相应路径。clean58配置见 [training_config.json](../results/act7/clean58_best50k/training_config.json)。

## 模型执行

模型执行由观测构建、策略推理、动作片段选择、时序融合和JAKA＋DH控制适配组成。相关实验按功能组织：

- `dh-act7-shadow`：观测接入、推理与模型执行入口。
- `dh-act7-executor-*`：执行协议、启动状态与夹爪指令适配。
- `dh-act7-temporal-v4-*`：按绝对控制时间融合动作预测。
- `dh-act7-visual-audit-*`：视觉输入对照分析。
- `dh-act7-tcp-eval-*`：TCP空间误差分析。

运行配置包括策略权重、训练归一化参数、相机顺序、初始状态和控制参数。真机操作前完成空场检查，并保持急停可用。

## 原生工作器与迁移准备

采集启动器同时核对源码快照与已选择的原生工作器。原验证环境的缓存记录包含工程绝对路径和二进制摘要；新的检出目录需要在目标 Linux 环境完成 SDK 安装、原生构建及对应版本绑定。

`assets/jaka_dh_8ms.xml` 与 `assets/dh_pge_50_26_proxy.xml` 是运行依赖，随源码保存。`build/` 中的编译产物、用户缓存选择记录、JAKA／XRobo SDK 由设备环境提供。

## DH7 π0.5 微调

实际 DH 七维接口位于 [training/pi05_dh](../training/pi05_dh/)，提供 HDF5 转换、双 RGB 与 state7/action7 适配、归一化、加载检查、LoRA 训练和留出轨迹评估。环境、基础权重和数据目录按该目录 README 配置。
