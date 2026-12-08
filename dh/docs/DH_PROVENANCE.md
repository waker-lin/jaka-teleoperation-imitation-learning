# 实验材料组织

## 代码与配置

控制与采集模块位于 `src/`、`native/`、`configs/`、`scripts/` 和 `tools/`。ACT实验位于 `experiments/act7/`，按训练、评估与执行器版本组织。

## 训练记录

`results/act7/first_best60k/` 和 `results/act7/clean58_best50k/` 分别保存两轮训练材料，包括训练配置、指标日志、归一化参数、训练完成记录、检查点选择记录及策略配置。

数据划分和归一化来源见 `datasets/clean58/`。

## 演示与调试

`media/teleoperation/` 保存人类遥操作示范；`media/debugging/` 保存模型执行片段、调试报告和相关日志。视频目录见 [media/catalog.json](../media/catalog.json)。

案例以“运行现象、定位过程、实现调整、执行结果”为线索，关联对应的执行版本和视频。入口见 [调试案例](DH_DEBUGGING.md)。
