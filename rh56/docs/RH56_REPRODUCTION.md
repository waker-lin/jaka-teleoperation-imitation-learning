# 安装与运行

## Linux环境与离线仿真

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/embodied-lab doctor
.venv/bin/embodied-lab sim smoke
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider   tests/test_rh56_hand_schema.py tests/test_quest_rh56_retarget.py   tests/test_rh56_serial_backend.py tests/test_physical_bottle_views.py
```

模型入口为 `assets/jaka_rh56_visual_coacd.xml`。仿真、协议和训练视图测试不发送真机命令。PC直连调度器使用Linux `grp`／`termios`，对应测试在Linux运行。

## JAKA SDK与原生线程

从厂商取得SDK后在本机配置如下目录；厂商二进制不随展示仓库分发：

```text
third_party/jaka_sdk/v2.2.7/linux/
├─ c_cpp/inc_of_c++/
└─ python3/{aarch64-linux-gnu,x86_64-linux-gnu}/libjakaAPI.so
```

```bash
cmake -S native/jaka_servo_worker -B build/jaka_servo_worker
cmake --build build/jaka_servo_worker -j
```

## 手部与臂手采集

运行前按实际环境核对 `configs/data_collection/physical_collection.yaml` 中设备IP、串口、相机标识、工作目录与输出路径，并按[真机操作流程](safety/REAL_HARDWARE_SAFETY.md)准备设备。

```bash
# 查看参数
scripts/run_quest_rh56_hand_test.sh --help
scripts/run_quest_jaka_rh56_teleop.sh --help

# 操作者在设备就绪后启动臂手联动与采集
scripts/run_quest_jaka_rh56_teleop.sh   --runtime-config configs/data_collection/physical_collection.yaml
```

手部通道标定与反馈频率由 `configs/hand/rh56_pc_direct_teleop.yaml` 管理，Quest手部几何标定由 `configs/hand/quest_rh56_real_retarget.yaml` 管理。

## 训练环境

```bash
git submodule update --init --recursive
scripts/check_training_dependencies.sh --require-image
scripts/train_physical_bottle_lerobot.sh strong-act
```

训练启动脚本锁定LeRobot提交、容器镜像和ResNet18初始化权重，并检查本地派生视图；依赖准备详见[ACT说明](../training/act/README.md)。输入数据位于 `data/`，派生视图、日志与检查点位于忽略的 `outputs/`，按环境另行归档。
