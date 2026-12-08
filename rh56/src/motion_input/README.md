# Quest 输入

`hts_protocol.py`解析手骨架，`controller_protocol.py`解析CTRL消息；输入观测携带来源与主机接收时间。共享输入模型支持左右手、控制器与头部位姿。

本目录负责协议与观测边界；手臂参考映射和RH56几何重定向在[quest_jaka_sim](../quest_jaka_sim/)，臂手物理入口在[tools](../../tools/)的 `quest_jaka_hardware.py`。

[Quest接入说明](../../docs/RH56_ENGINEERING.md#quest-input) · [传输协议](../../docs/motion_input/QUEST_CONTROLLER_TRANSPORT_HOST.md)
