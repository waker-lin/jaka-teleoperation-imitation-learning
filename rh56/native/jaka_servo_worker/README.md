# JAKA 原生关节执行

`main.cpp`负责SDK连接、ServoJ发送、状态反馈与停止处理；`joint_servo_resampler.hpp`负责关节目标重采样；`resampler_c_api.cpp`提供便携C接口。

输入为共享层已接受的六关节目标，原生线程不重新进行位姿映射或IK。Linux构建需要本机JAKA SDK，安装目录与命令见[复现说明](../../docs/RH56_REPRODUCTION.md#jaka-sdk与原生线程)。

[共享运行时](../../src/teleoperation/) · [机械臂接入说明](../../docs/RH56_ENGINEERING.md#jaka-control)
