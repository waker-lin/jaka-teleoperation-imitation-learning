# 方法与模块说明

| 内容 | 入口 |
| --- | --- |
| DH | [机械臂与平行夹爪的完整说明](../dh/README.md) |
| RH56 | [机械臂与灵巧手的完整说明](../rh56/README.md) |
| 灵巧手驱动 | [六通道、串口调度与接触反馈](../rh56/src/rh56_driver/) |
| RH56 机械臂执行 | [EDG 接口、PWL 重采样与执行时序](../rh56/native/jaka_servo_worker/) |
| DH 机械臂执行 | [EDG、异步健康监控与 DH 交易](../dh/native/jaka_servo_worker/) |
| DH 遥操作 | [输入、参考映射、滤波与接管](../dh/src/teleoperation/) |
| DH 夹爪 | [Trigger 门控、异步总线与 state7/action7](../dh/src/dh_gripper/) |
| Quest 手骨架 | [OpenXR 官方骨架图、21 点解析与六通道重定向](../rh56/src/motion_input/) |
