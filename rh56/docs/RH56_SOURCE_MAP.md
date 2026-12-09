# RH56 源码导航

## 主入口与调用关系

```text
scripts/run_quest_jaka_rh56_teleop.sh
  → tools/quest_jaka_hardware.py combined-normal-teleop
  ├─ motion_input + quest_jaka_sim：输入、参考位姿与目标生成
  ├─ teleoperation：AcceptedArmTarget、发送边界与反馈
  ├─ native/jaka_servo_worker：重采样、EDG 关节伺服与时序
  ├─ rh56_driver：六通道目标、串口调度与接触停止
  └─ episode_dataset：相机、状态、动作与质量记录
```

| 职责 | 主要文件 | 文件夹 |
| --- | --- | --- |
| Quest骨架与CTRL协议 | `hts_protocol.py`、`controller_protocol.py` | [motion_input](../src/motion_input/) |
| 手部重定向与拇指耦合 | `hand_retarget.py` | [quest_jaka_sim](../src/quest_jaka_sim/) |
| 参考映射、连续IK | `smooth_session.py`、`precision_mapping.py` | [quest_jaka_sim](../src/quest_jaka_sim/) |
| One Euro位置与四元数滤波 | `se3.py` | [quest_jaka_sim](../src/quest_jaka_sim/) |
| 离合、参考重建与恢复状态 | `clutch.py`、`smooth_session.py` | [quest_jaka_sim](../src/quest_jaka_sim/) |
| 连续IK、关节约束 | `palm_target_ik.py` | [jaka_driver_adapter](../src/jaka_driver_adapter/) |
| 已接受目标、适配与传输 | `accepted_target.py`、`jaka/quest_adapter.py`、`wire.py` | [teleoperation](../src/teleoperation/) |
| 原生关节执行 | `main.cpp`、`joint_servo_resampler.hpp` | [jaka_servo_worker](../native/jaka_servo_worker/) |
| RH56通道与协议 | `hand_schema.py`、`serial_backend.py` | [rh56_driver](../src/rh56_driver/) |
| 命令优先、分频反馈、接触停止 | `pc_direct_worker.py`、`pc_direct_control.py`、`telemetry.py` | [rh56_driver](../src/rh56_driver/) |
| 相机与RGB-D预处理 | `realsense_adapter.py`、`depth_processing.py` | [vision_interface](../src/vision_interface/) |
| 录制与因果对齐 | `runtime.py`、`episode.py` | [episode_dataset](../src/episode_dataset/) |
| 分段与训练视图 | `physical_bottle_materialization.py`、`training_views.py` | [episode_dataset](../src/episode_dataset/) |
| LeRobot导出与加载检查 | `lerobot_physical_bottle.py` | [tools](../tools/) |
| ACT训练与评估 | `train_physical_bottle_lerobot.sh`、`evaluate_physical_bottle_nominal52_checkpoints.sh` | [scripts](../scripts/) |
| 检查点观测／动作契约 | `act_contract.py` | [embodiment_core](../src/embodiment_core/) |
| 动作片段绝对时间融合 | `act_temporal_executor.py` | [embodiment_core](../src/embodiment_core/) |
| 模型推理与真机执行 | `act_shadow_model_worker.py`、`act_physical_rollout.py` | [tools](../tools/) |
| π0.5数据与视觉／动作转换 | `openpi_adapter.py`、`openpi_config.py` | [training/pi05](../training/pi05/) |
| LoRA训练、检查点与恢复管理 | `scripts/openpi_runner.py`、`scripts/train_weekend.sh` | [training/pi05](../training/pi05/) |

## 测试入口

- `tests/test_quest_rh56_retarget.py`：手部映射、尺度与标定。
- `tests/test_rh56_hand_schema.py`：六通道顺序、方向与转换。
- `tests/test_rh56_serial_backend.py`：协议报文与寄存器解析。
- `tests/test_rh56_command_priority_scheduler.py`：命令优先级和反馈调度（Linux）。
- `tests/test_physical_bottle_views.py`：双视角训练窗口和动作语义。
- `tests/test_training_config_layout.py`：训练配置职责与路径。

重定向、串口和训练窗口测试可离线运行。实际设备命令仅由独立操作入口发起。
