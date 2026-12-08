# π0.5 / OpenPI

本目录将JAKA Mini2＋RH56的双视角示范接入π0.5 LoRA训练。输入包含工作台／腕部RGB、12维实测状态、任务文本与16步绝对动作片段；模型内部使用32维动作宽度，输出变换恢复12维臂手目标。

`openpi_adapter.py`维护固定任务与训练验证视图，`openpi_config.py`维护视觉槽位mask、状态／动作变换和LoRA配置，`scripts/`提供训练、验证、状态与检查点恢复流程。

[LoRA适配与运行说明](RUNBOOK.md) · [模型配置](../../configs/training/pi05/physical_bottle.yaml) · [数据语义](../../docs/RH56_DATASET.md)
