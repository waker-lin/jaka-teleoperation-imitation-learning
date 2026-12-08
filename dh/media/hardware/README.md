# 硬件图片与接入索引

| 设备 | 项目接入 | 图片来源 |
|---|---|---|
| DH PGE-50-26-O-S-M1 | [DH控制程序](../../src/dh_gripper/) · [控制与反馈](../../docs/DH_ENGINEERING.md#dh-gripper) | `dh-installed.jpg`取自用户提供的`VID20261203144227.mp4`第1秒，保留夹爪本体与白色指尖；`dh-pge.png`保留官方PGE系列产品图 |
| Meta Quest 3 | [Quest／Unity／XRobo输入](../../docs/DH_ENGINEERING.md#quest-input) | [Meta官方产品页](https://www.meta.com/quest/quest-3/buy-now/)，头显与Touch Plus控制器产品图 |
| JAKA Mini 2 | [原生控制与时序](../../docs/DH_ENGINEERING.md#jaka-control) | [JAKA官方产品页](https://www.jaka.com/en_eu/productDetails/JAKA_Mini_2/)，Mini 2产品图 |

产品图片版权归相应权利人所有。

## 控制程序

- [DH控制模块](../../src/dh_gripper/)与[Trigger联动](../../tools/dh_xrobo_trigger.py)。
- [Quest／XRobo遥操作入口](../../tools/quest_jaka_xrobo_arm.py)与[输入接收](../../src/motion_input/xrobo_process.py)。
- [JAKA原生ServoJ进程](../../native/jaka_servo_worker/)与[映射和IK会话](../../src/quest_jaka_sim/smooth_session.py)。
