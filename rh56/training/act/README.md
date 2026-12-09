# ACT：双视角臂手联合策略

![ACT 官方网络结构：CVAE 编码器与动作片段策略](https://tonyzhaozh.github.io/aloha/resources/algo.png)

图：ACT 官方项目页的原始网络图，左侧为训练时的 CVAE 编码器，右侧为条件动作策略。[来源：Zhao et al., RSS 2023](https://tonyzhaozh.github.io/aloha/)。

## 任务与模型

瓶体从桌面抓起后放置在纸盒平台。策略以当前工作台／腕部RGB和12维实测状态为条件，输出未来60步12维绝对动作；前六维为手臂关节目标，后六维为RH56主动通道目标。

采用LeRobot ACT：ResNet18视觉骨干、512维Transformer隐空间、8个注意力头、4层编码器与1层解码器；训练时CVAE编码示范动作序列，潜变量维度32，KL权重10。动作预测长度、实际消费步数、执行时序融合分别由相应层管理，配置中 `n_action_steps=1`、`temporal_ensemble_coeff=null`。

## 配置与输出

| 配置 | 职责 |
| --- | --- |
| [shared/physical_bottle.yaml](../../configs/training/shared/physical_bottle.yaml) | 源审核、逻辑任务分段、训练／验证划分和视图 |
| [act/physical_bottle.yaml](../../configs/training/act/physical_bottle.yaml) | 标准ACT数据视图 |
| [act/lerobot.json](../../configs/training/act/lerobot.json) | chunk60、batch16、AdamW、学习率1e-5、100k更新步 |

训练／验证按轨迹隔离，归一化仅使用训练集。保存频率为10k步，日志频率200步，检查点与训练输出写入 `outputs/training/physical_bottle_v4_nominal52/act_strong_run`。

```bash
scripts/check_training_dependencies.sh --require-image
scripts/train_physical_bottle_lerobot.sh strong-act
scripts/evaluate_physical_bottle_nominal52_checkpoints.sh
```

训练脚本检查镜像 `jaka-lerobot-dev:snapshot-before-raw-mount` 的固定ID、LeRobot提交 `f66e5128ecb2456e8c54a63d15404fa59c16aebc` 与本地ResNet18权重。镜像和缓存需在运行主机准备，脚本采用禁网容器启动。

## 评估

离线评估使用记录观测构造动作窗口，对检查点进行teacher-forced比较，分析预测误差和动作跨度覆盖；真机演示见[首页](../../README.md#演示)。视频时间区间及执行性质记录在[片段manifest](../../media/demos/clips.json)。

方法：[ACT / Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware](https://github.com/tonyzhaozh/act)；训练框架：[LeRobot](https://github.com/huggingface/lerobot)。

## 部署接口

`tools/act_physical_rollout.py`组合双相机读取、隔离模型工作进程、JAKA原生执行和RH56直连驱动。`src/embodiment_core/act_contract.py`从检查点读取图像键、图像形状、状态和动作维度及chunk长度，构建与训练一致的观测。

`src/embodiment_core/act_temporal_executor.py`将第h步预测映射到 `query_command_tick + h`，只融合指向当前执行tick的候选。候选按查询先后排列，以 `exp(-coefficient × ordinal)` 加权；正系数时较早查询权重较大。日志保存查询时间、使用的horizon、贡献者权重、观测年龄与控制阶段耗时，供离线定位时序问题。

```bash
PYTHONPATH=src .venv/bin/python tools/act_physical_rollout.py --help
```

模型实机入口依赖Linux设备环境和检查点；设备就绪与实际动作执行按独立操作流程进行。
