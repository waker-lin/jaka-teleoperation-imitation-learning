# JAKA原生控制工作进程

| 文件 | 职责 |
|---|---|
| [main.cpp](main.cpp) | ServoJ控制、异步健康监控、DH通信与运行指标 |
| [joint_servo_resampler.hpp](joint_servo_resampler.hpp) | 关节目标到原生控制周期的重采样 |
| [resampler_c_api.cpp](resampler_c_api.cpp)与[resampler_c_api.h](resampler_c_api.h) | 重采样器C接口 |
| [CMakeLists.txt](CMakeLists.txt) | 原生构建配置 |

Python侧通过[输出适配](../../src/teleoperation/jaka/)与[运行时模块](../../src/teleoperation/runtime/)管理目标发送、状态接收和进程生命周期。构建入口见[BUILD_STATE7_NATIVE.sh](../../BUILD_STATE7_NATIVE.sh)。

[项目说明](../../docs/DH_ENGINEERING.md#jaka-control) · [完整机械臂调用链](../../docs/DH_SOURCE_MAP.md#jaka-control)
