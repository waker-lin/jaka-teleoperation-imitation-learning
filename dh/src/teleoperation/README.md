# 遥操作控制模块

本目录组织控制契约、接受目标、输出适配、进程通信与运行生命周期。

| 文件或目录 | 职责 |
|---|---|
| [input/](input/) | 输入控制模块 |
| [transforms/](transforms/)与[processing/](processing/) | 输入变换与处理 |
| [accepted_target.py](accepted_target.py) | 经过检查的关节目标表示 |
| [jaka/](jaka/) | JAKA输出适配 |
| [runtime/](runtime/) | 原生工作进程与控制生命周期 |
| [wire.py](wire.py) | 目标与状态进程通信 |

Quest／XRobo会话由[遥操作入口](../../tools/quest_jaka_xrobo_arm.py)组织，连接[运动输入接收](../motion_input/)与[共享映射、IK会话](../quest_jaka_sim/)。

## 从输入到执行

接管时锁存输入与TCP参考，相对SE(3)映射经One Euro位置／姿态滤波后进入连续IK与可行性检查，形成 `AcceptedArmTarget`。输出适配器通过IPC将已接受关节目标交给原生线程，完成关节重采样、ServoJ和状态回传。

Clutch释放时保持，再次按下重建参考；输入过期进入HOLD，原生线程监控目标与心跳年龄。夹爪目标由Trigger门控独立生成，通过同会话的DH异步线程处理。

[映射、滤波与控制架构](../../docs/DH_ARCHITECTURE.md#continuous-control) · [夹爪控制流程](../dh_gripper/README.md#控制流程)

[项目说明](../../docs/DH_ENGINEERING.md#quest-input) · [完整遥操作调用链](../../docs/DH_SOURCE_MAP.md#quest-teleoperation)
