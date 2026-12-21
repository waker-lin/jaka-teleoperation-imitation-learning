<p align="center"><img src="media/readme/banner.png" width="100%" alt="JAKA–RH56 Dexterous Robot Learning"></p>

<h1 align="center">JAKA–RH56 Dexterous Robot Learning</h1>
<p align="center">Quest 手部遥操作 · 臂手协同 · 双视角示范采集 · ACT 灵巧抓取</p>
<p align="center">Python · C++ · PyTorch / LeRobot · JAX / OpenPI · MuJoCo</p>
<p align="center"><a href="#演示">演示</a> · <a href="#系统架构">系统架构</a> · <a href="#快速开始">快速开始</a> · <a href="#数据与训练">数据与训练</a> · <a href="docs/README.md">文档</a></p>

面向 JAKA Mini 2 机械臂与 Inspire RH56DFX 五指灵巧手的模仿学习系统。将 Quest 手部骨架映射为六个主动执行通道，与机械臂位姿遥操作协同采集示范；以工作台／腕部双 RGB 图像和 12维本体状态训练 ACT 策略，预测机械臂与手指的联合动作序列，完成瓶体抓取、搬运与平台放置。

## 演示

### ACT 自主抓取与放置

**接近 → 多指包络 → 提起搬运 → 平台放置 → 松手撤离**。以下为 ACT 模型自主执行的抓取、放置与臂手协同片段，均以 **4倍速** 展示。

<div align="center">

<table align="center">
  <tr>
    <td width="33%" align="center"><a href="media/demos/bottle-transfer-a-4x.mp4"><img src="media/demos/bottle-transfer-a-4x.gif" height="240" alt="ACT自主接近与包络抓取，4倍速"></a></td>
    <td width="33%" align="center"><a href="media/demos/bottle-transfer-b-4x.mp4"><img src="media/demos/bottle-transfer-b-4x.gif" height="240" alt="ACT自主提起与平台放置，4倍速"></a></td>
    <td width="33%" align="center"><a href="media/demos/bottle-transfer-c-4x.mp4"><img src="media/demos/bottle-transfer-c-4x.gif" height="240" alt="ACT自主抓取搬运与松手，4倍速"></a></td>
  </tr>
  <tr><td align="center">包络抓取</td><td align="center">平台放置</td><td align="center">臂手协同</td></tr>
</table>

</div>

[查看全部演示片段](media/demos/) · [片段与原视频时间映射](media/demos/clips.json)

## 系统架构

<p align="center"><img src="media/readme/system-architecture.png" alt="遥操作、数据与策略学习链路"></p>

- **手部重定向**：Quest 21点手骨架经掌局部坐标系与尺度归一化，转换为四指屈曲、拇指屈曲和侧摆六通道目标；结合捏合意图、标定曲线和上一帧解维持连续输出。
- **臂手协同控制**：手臂通过相对 SE(3) 映射、One Euro 滤波、连续逆运动学与可行性检查生成 `AcceptedArmTarget`；手指通过独立 USB／RS485 工作线程下发，并记录位置、电流、力和状态反馈。
- **示范与学习**：双相机记录、实测状态与已接受动作按主机单调时钟对齐，经人工任务分段和质量校验导出训练视图；ACT 联合预测六轴手臂与六通道手部动作。

[架构与数据流](docs/RH56_ARCHITECTURE.md) · [完整源码导航](docs/RH56_SOURCE_MAP.md)

### 位姿映射与连续控制

接管时锁存人手、机械臂和头部水平朝向的参考，将相对运动转换为机器人基坐标系中的平移与工具局部旋转。One Euro滤波在低速时抑制抖动、随运动速度提高响应；连续IK结合上一已接受解、关节限位和碰撞检查，生成连贯的关节目标。Clutch释放时保持，重新按下时重建参考；输入过期进入HOLD，原生工作线程通过心跳与命令超时监控输出链路。

[SE(3)、滤波、IK与接管状态详解](docs/RH56_ARCHITECTURE.md#位姿映射滤波与连续ik)

### 硬件与接入

<table align="center">
  <tr>
    <th width="33%"><a href="docs/RH56_ENGINEERING.md#rh56-hand">RH56 五指灵巧手</a></th>
    <th width="33%"><a href="docs/RH56_ENGINEERING.md#quest-input">Quest 手部输入</a></th>
    <th width="33%"><a href="docs/RH56_ENGINEERING.md#jaka-control">JAKA 六轴机械臂</a></th>
  </tr>
  <tr>
    <td align="center"><a href="docs/RH56_ENGINEERING.md#rh56-hand"><img src="media/hardware/rh56dfx.jpg" height="180" alt="Inspire RH56DFX"></a></td>
    <td align="center"><a href="docs/RH56_ENGINEERING.md#quest-input"><img src="media/hardware/meta-quest-3.webp" height="180" alt="Meta Quest 3"></a></td>
    <td align="center"><a href="docs/RH56_ENGINEERING.md#jaka-control"><img src="media/hardware/jaka-mini-2.png" height="180" alt="JAKA Mini 2"></a></td>
  </tr>
  <tr>
    <td align="center"><a href="https://en.inspire-robots.com/product/rh56dfx/"><b>Inspire RH56DFX ↗</b></a><br>六主动通道 · RS485 · 位置与力反馈</td>
    <td align="center"><a href="https://www.meta.com/quest/quest-3/buy-now/"><b>Meta Quest 3 ↗</b></a><br>21点手骨架 · 控制器离合 · 位姿输入</td>
    <td align="center"><a href="https://www.jaka.com/en_eu/productDetails/JAKA_Mini_2/"><b>JAKA Mini 2 ↗</b></a><br>连续逆解 · 关节目标 · 原生 EDG 关节伺服</td>
  </tr>
  <tr>
    <td align="center"><a href="src/rh56_driver/"><b>灵巧手控制程序 →</b></a><br>通道映射 · 总线调度 · 接触保持</td>
    <td align="center"><a href="src/motion_input/"><b>Quest 输入程序 →</b></a><br>骨架解析 · 几何重定向 · 接管</td>
    <td align="center"><a href="native/jaka_servo_worker/"><b>机械臂控制程序 →</b></a><br>EDG 接口 · 重采样 · 执行时序</td>
  </tr>
</table>

<a id="hand-control"></a>
### 灵巧手控制：从人手重定向到接触反馈

RH56的五指动作由六个主动通道协调：四指屈曲、拇指屈曲与拇指侧摆。遥操作阶段，Quest手骨架经过掌局部坐标系、尺度归一化和捏合特征提取，生成这六个通道的目标；ACT部署阶段，模型直接预测手部目标，与手臂六轴目标共同构成12维动作，接入同一套RH56驱动。

- **几何与通道标定**：以关节角度和掌部尺度构建归一化特征，结合指屈曲端点和拇指对掌曲线建立映射；在驱动边界统一通道顺序与开合方向，使几何特征、归一化目标和寄存器值对应一致。
- **命令与反馈解耦**：独立串口线程维护最新目标，优先处理到期命令，分频读取位置、力、电流及状态；精确重复抑制与异步遥测减少串口占用和写盘干扰。
- **反馈限定闭合**：启动时以实测位置建立保持目标；闭合过程中，新鲜力反馈决定允许继续闭合的预算，力增量触发接触候选，再结合位置进展与连续样本确认接触保持，张开指令解除保持。

[Quest 关节点原图与重定向公式](src/motion_input/) · [拇指耦合曲线、通道转换与反馈控制](src/rh56_driver/)

## 快速开始

```bash
git clone --recurse-submodules https://github.com/waker-lin/jaka-teleoperation-imitation-learning.git
cd jaka-teleoperation-imitation-learning/rh56
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/embodied-lab doctor
.venv/bin/embodied-lab sim smoke
```

运行与命令行工具面向 Linux；离线仿真可先验证模型与关节链。JAKA SDK、设备配置与臂手联动入口见[安装与运行](docs/RH56_REPRODUCTION.md)。

## 数据与训练

任务为 **Pick up the bottle and place it on the cardboard box.** 训练配置将完整任务拆为可追溯的逻辑轨迹，保留接近、抓取、搬运、放置和松手阶段；训练／验证按轨迹分离，归一化统计仅来自训练集。

| 项目 | RH56 ACT 配置 |
| --- | --- |
| 视觉观测 | 工作台＋腕部双 RGB |
| 本体状态 | 12维：手臂六轴实测关节＋灵巧手六通道实测位置 |
| 动作标签 | 12维：手臂已接受关节目标＋灵巧手六通道绝对目标 |
| 数据采样 | 30 Hz |
| 固定数据版本 | 52条逻辑轨迹，33,111个同步样本 |
| 固定任务划分 | 37条训练／15条验证轨迹 |
| 图像编码器 | ImageNet 预训练 ResNet18 |
| 策略 | ACT，CVAE 潜变量32，动作片段60步 |
| 优化配置 | AdamW，batch16，学习率 `1e-5`，100,000更新步 |

```bash
# 审核、导出并验证 RH56 训练视图
PYTHONPATH=src .venv/bin/python -m episode_dataset.cli audit-physical-bottle   --config configs/training/shared/physical_bottle.yaml
PYTHONPATH=src .venv/bin/python -m episode_dataset.cli materialize-physical-bottle   --config configs/training/shared/physical_bottle.yaml
PYTHONPATH=src .venv/bin/python -m episode_dataset.cli validate-physical-bottle   data/training/physical_bottle_v4_nominal52

# 在已配置的 GPU 训练容器环境中启动 ACT
scripts/check_training_dependencies.sh --require-image
scripts/train_physical_bottle_lerobot.sh strong-act
```

[数据语义与对齐](docs/RH56_DATASET.md) · [ACT训练与评估](training/act/README.md) · [训练配置](configs/training/act/lerobot.json)

### ACT 网络与联合动作

<p align="center"><img src="https://tonyzhaozh.github.io/aloha/resources/algo.png" alt="ACT 官方网络结构：CVAE 编码器与动作片段策略"></p>

图：ACT 官方项目页的原始网络图，左侧为训练时的 CVAE 编码器，右侧为条件动作策略。[来源：Zhao et al., RSS 2023](https://tonyzhaozh.github.io/aloha/)。

双视角 RGB 与 12 维臂手状态作为条件，CVAE 编码示范动作片段，Transformer 联合预测六轴手臂与六通道灵巧手动作：

$$
\hat A_t=\pi_\theta(I_t^{\mathrm{workspace}},I_t^{\mathrm{wrist}},s_t,z),
\qquad\hat A_t\in\mathbb R^{60\times12}.
$$

训练联合优化动作重建和 KL 正则；推理取 $z=0$，每个动作保留其未来执行步索引。

### 模型部署

检查点契约统一图像键、图像尺寸和状态／动作维度。推理进程输出完整动作片段，执行器以绝对控制tick对齐重叠预测，再交给机械臂和灵巧手适配器；每次下发保留对应查询、预测步、融合权重与观测年龄。执行器提供逐tick查询和异步推理两种模式，通过观测／策略年龄检查、动作范围校验与原生超时监控管理模型和设备之间的频率差异。

[模型与时间融合源码](src/embodiment_core/) · [真机执行入口](tools/act_physical_rollout.py) · [部署说明](training/act/README.md#部署接口)

### π0.5 / OpenPI LoRA 适配

<p align="center"><img src="https://arxiv.org/html/2504.16054v1/Figure_3.png" alt="π0.5 官方模型与训练流程"></p>

图：π0.5 论文 Figure 3，展示官方预训练、后训练及连续动作专家。[来源：Physical Intelligence, 2025](https://arxiv.org/html/2504.16054v1#S4)。本项目由 `pi05_base` 接入任务示范与 LoRA 适配。

基于OpenPI官方JAX实现，将同一套RH56示范转换为固定划分的LeRobot视图，以双RGB、12维状态、12维绝对动作和任务文本接入 `pi05_base`。项目配置使用 `gemma_2b_lora` 与 `gemma_300m_lora`，统一数据变换、归一化、微调启动、检查点保存及恢复流程。

适配层将12维状态／动作补齐到模型内部32维，输出时恢复前12维；工作台与腕部映射到两个视觉槽位，第三槽位显式mask。动作接口保持手臂六轴＋RH56六主动通道的顺序，与机器人控制端的数据语义一致。

[LoRA适配与运行说明](training/pi05/RUNBOOK.md) · [数据与模型变换源码](training/pi05/) · [微调配置](configs/training/pi05/physical_bottle.yaml)

## 仓库结构

```text
src/              Quest输入、手部重定向、RH56驱动、遥操作与数据集
native/           JAKA原生工作线程与关节重采样
tools/            仿真、臂手联动、采集与训练视图入口
scripts/          运行与训练启动脚本
configs/          输入、手部标定、控制、相机与ACT配置
training/         ACT与OpenPI数据适配、训练配置和运行接口
assets/           JAKA＋RH56 MuJoCo模型、碰撞网格与拇指标定表
docs/             架构、工程接入、数据语义与复现
media/            ACT实机视频、四倍速预览与硬件图片
```

## 关键工程实现

| 问题 | 实现 | 源码入口 |
| --- | --- | --- |
| 人手与欠驱动机械手结构不同 | 掌局部系、尺度归一化、指屈曲特征与捏合意图，统一六通道输出 | [手部重定向](src/quest_jaka_sim/) |
| 拇指关节耦合与寄存器方向不同 | 标定表确定相对行程和关节耦合，显式转换协议顺序与开合方向 | [通道与标定](src/rh56_driver/) |
| 串口读写竞争影响手指响应 | 命令优先工作线程、精确重复抑制、分频反馈和有界异步记录 | [RH56调度](src/rh56_driver/) |
| 接触物体后继续闭合 | 新鲜力反馈限定闭合预算，结合位置停滞与连续样本锁定接触 | [接触停止](src/rh56_driver/) |
| 仿真与真机重复求解造成动作不一致 | 共享不可变已接受关节目标，原生线程消费目标并重采样 | [臂手运行时](src/teleoperation/) |

工程细节与代码对应关系见[源码导航](docs/RH56_SOURCE_MAP.md)。

项目维护与演示制作 · [@waker-lin](https://github.com/waker-lin) · [引用信息](../CITATION.cff)
