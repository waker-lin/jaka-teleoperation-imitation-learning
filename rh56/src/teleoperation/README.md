# 臂手协同运行时

`accepted_target.py`定义已接受目标边界，`jaka/quest_adapter.py`把共享目标交给JAKA通道，`runtime/arm_only.py`管理原生进程，`wire.py`管理目标与状态报文。目标生成在上游完成，物理适配器直接消费关节目标。

联合RH56运行由[tools/quest_jaka_hardware.py](../../tools/quest_jaka_hardware.py)组合手臂适配器、[RH56工作线程](../rh56_driver/)和[数据运行时](../episode_dataset/)。

[完整源码导航](../../docs/RH56_SOURCE_MAP.md)
