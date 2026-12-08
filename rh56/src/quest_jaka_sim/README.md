# 位姿映射、手部重定向与仿真

| 文件 | 职责 |
| --- | --- |
| `hand_retarget.py` | 21点手骨架、掌局部系、尺度归一化、指屈曲与捏合特征、拇指耦合 |
| `smooth_session.py` | 参考捕获、平滑会话与共享目标生成 |
| `precision_mapping.py` | 位姿映射与连续目标生成 |
| `se3.py` | SE(3)变换、One Euro位置／四元数滤波 |
| `clutch.py` | 离合、参考捕获与恢复状态 |
| `live_controller.py` | 控制器离合状态 |
| `live_input.py` | 输入接收工作线程 |

RH56六个主动通道在仿真执行器与真机协议间显式转换。标定参数位于[configs/hand](../../configs/hand/)，拇指表位于[assets](../../assets/)。

[系统架构](../../docs/RH56_ARCHITECTURE.md) · [RH56驱动](../rh56_driver/)
