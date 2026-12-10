# 硬件与工程接入

<a id="rh56-hand"></a>
## RH56 灵巧手

[Inspire RH56DFX](https://en.inspire-robots.com/product/rh56dfx/) 为本项目五指末端，使用六个主动执行通道：

```text
index, middle, ring, pinky, thumb_close, thumb_lateral
```

驱动经PC直连USB／RS485通信，配置为115200波特率。`hand_schema.py`统一通道顺序、原始开合值、归一化方向和安全范围；`serial_backend.py`负责报文、寄存器和反馈解码；`pc_direct_worker.py`负责任务调度；`pc_direct_control.py`实现基于实测状态的激活和接触停止。

配置将命令调度设为40 Hz，角度反馈15 Hz，电流、力、状态与错误反馈各10 Hz；这些为配置频率。调度器记录命令迟到、交易耗时、反馈年龄与输入到发送延迟，运行表现通过这些统计核对。力反馈保留 `FORCE_ACT` 原始计数及来源时间。

接触停止使用新鲜力反馈和角度进展：限定单次力样本允许的闭合预算，在闭合后检测到力增量与目标／实测间隙条件时临时保持，再结合位置进展和连续样本确认锁定；重新张开解除接触状态。具体参数见[手部配置](../configs/hand/rh56_pc_direct_teleop.yaml)。

[驱动源码、拇指标定曲线与实机时序统计](../src/rh56_driver/) · [重定向与标定文件夹](../src/quest_jaka_sim/)

<a id="quest-input"></a>
## Quest 手部与控制器输入

Quest3提供右手21点骨架、控制器离合和参考位姿。输入协议解析、接收时间戳和骨架命名属于 `motion_input`；手臂映射与手部重定向属于 `quest_jaka_sim`。手臂和手部离合分别控制输出通道，重建参考时要求释放后重新按下。

重定向标定包括掌宽、手指屈曲端点、拇指弯曲曲线与侧摆对掌范围；拇指相对行程及被动关节耦合保存在[标定表](../assets/rh56_thumb_table_calibration.json)。

[输入源码文件夹](../src/motion_input/) · [重定向实现文件夹](../src/quest_jaka_sim/) · [协议说明](motion_input/QUEST_CONTROLLER_TRANSPORT_HOST.md)

<a id="jaka-control"></a>
## JAKA 机械臂

JAKA Mini2接收已接受的六关节目标。共享Python层完成参考映射和IK，原生工作线程完成重采样与EDG 关节伺服。反馈、输入新鲜度、可行性和停止行为由既有运行时管理。

构建需要在本机配置JAKA SDK；设备地址与串口按实际环境填写运行配置。真机联动入口为 `scripts/run_quest_jaka_rh56_teleop.sh`，操作步骤见[复现说明](RH56_REPRODUCTION.md)。

[原生控制文件夹](../native/jaka_servo_worker/) · [共享目标与运行时](../src/teleoperation/)

## 图片

RH56图片来自上方Inspire官方产品页；Quest与JAKA产品图沿用同组项目的硬件展示素材。安装与空间关系以实机演示画面为准。
