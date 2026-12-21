<p align="center">
  <img src="media/readme/banner.png" alt="JAKA–DH Robot Learning" width="100%">
</p>

<h1 align="center">JAKA–DH Robot Learning</h1>

<p align="center">Quest 遥操作 · 双视角示范采集 · ACT 策略训练 · 真机抓取放置</p>
<p align="center">Python · C++ · PyTorch / LeRobot · MuJoCo · Quest / XRobo</p>

<p align="center">
  <a href="#演示">演示</a> ·
  <a href="#系统架构">系统架构</a> ·
  <a href="#快速开始">快速开始</a> ·
  <a href="#数据与训练">数据与训练</a> ·
  <a href="docs/README.md">文档</a>
</p>

面向 JAKA 机械臂与 DH 夹爪的模仿学习系统。通过Quest遥操作采集抓取放置示范，以工作台／腕部双RGB图像与7维本体状态为条件训练ACT策略，预测六轴关节与夹爪动作序列，并接入真机闭环执行。

## 演示

### ACT 抓取与放置

**接近 → 抓取 → 搬运 → 放置 → 松爪撤离**。三段ACT模型执行均以 **4倍速** 展示；左侧为工作台视角，右侧为腕部视角。

<table align="center">
  <tr>
    <td width="33%" align="center"><a href="media/readme/act-demo-01-4x.mp4"><img src="media/readme/act-demo-01-4x.gif" alt="ACT完整抓取放置，4倍速" width="280"></a></td>
    <td width="33%" align="center"><a href="media/readme/act-demo-04-4x.mp4"><img src="media/readme/act-demo-04-4x.gif" alt="ACT搬运与盒内放置，4倍速" width="280"></a></td>
    <td width="33%" align="center"><a href="media/readme/act-demo-05-4x.mp4"><img src="media/readme/act-demo-05-4x.gif" alt="ACT放置与松爪撤离，4倍速" width="280"></a></td>
  </tr>
  <tr><td align="center">抓取与放置</td><td align="center">搬运入盒</td><td align="center">松爪撤离</td></tr>
</table>

[查看演示视频索引](media/README.md)

## 系统架构

<p align="center"><img src="media/readme/system-architecture.png" alt="从示范采集到闭环执行"></p>

系统按三条链路组织：

- **控制链路**：Quest输入解析、目标映射、JAKA原生控制工作线程与DH驱动。
- **数据链路**：双相机子进程、图像复制、视频写入、时间对齐与训练数据导出。
- **学习与执行链路**：ACT训练、观测构建、动作片段预测、绝对时间融合与指令下发。

运行日志关联相机观测、实测状态、已接受动作、模型预测及执行反馈，用于分析抓取放置各阶段。

[模块与接口](docs/DH_ARCHITECTURE.md) · [功能索引](docs/CAPABILITIES.md)

### 硬件与接入

上方图片与设备标题进入本项目说明，中间型号链接到官网，下方入口进入对应源码文件夹。

<table align="center">
  <tr>
    <th width="33%"><a href="docs/DH_ENGINEERING.md#dh-gripper">DH 电动平行夹爪</a></th>
    <th width="33%"><a href="docs/DH_ENGINEERING.md#quest-input">Quest 运动输入</a></th>
    <th width="33%"><a href="docs/DH_ENGINEERING.md#jaka-control">JAKA 六轴机械臂</a></th>
  </tr>
  <tr>
    <td align="center"><a href="docs/DH_ENGINEERING.md#dh-gripper"><img src="media/hardware/dh-pge.png" height="180" alt="DH PGE系列电动平行夹爪"></a></td>
    <td align="center"><a href="docs/DH_ENGINEERING.md#quest-input"><img src="media/hardware/meta-quest-3.webp" height="180" alt="Meta Quest 3及Touch Plus控制器"></a></td>
    <td align="center"><a href="docs/DH_ENGINEERING.md#jaka-control"><img src="media/hardware/jaka-mini-2.png" height="180" alt="JAKA Mini 2六轴机械臂"></a></td>
  </tr>
  <tr>
    <td align="center"><a href="https://en.dh-robotics.com/dh_product_model/pge-50-26-en"><b>PGE-50-26-O-S-M1 ↗</b></a><br>RS485协议 · 开合控制 · 反馈缓存</td>
    <td align="center"><a href="https://www.meta.com/quest/quest-3/buy-now/"><b>Meta Quest 3 ↗</b></a><br>6DoF位姿 · Grip／Trigger · XRobo</td>
    <td align="center"><a href="https://www.jaka.com/en_eu/productDetails/JAKA_Mini_2/"><b>JAKA Mini 2 ↗</b></a><br>关节目标 · 原生 EDG 关节伺服 · 时序监控</td>
  </tr>
  <tr>
    <td align="center"><a href="src/dh_gripper/"><b>夹爪控制程序 →</b></a><br>Trigger 门控 · 异步通信 · 状态动作</td>
    <td align="center"><a href="src/teleoperation/"><b>遥操作程序 →</b></a><br>输入解析 · 位姿映射 · 连续 IK</td>
    <td align="center"><a href="native/jaka_servo_worker/"><b>机械臂控制程序 →</b></a><br>EDG 接口 · 重采样 · 执行时序</td>
  </tr>
</table>

### 遥操作：从控制器位姿到已接受目标

Quest3的控制器6DoF位姿、Grip和Trigger经XRobo接收进程进入共享会话。接管时锁存控制器、TCP和头部水平参考，通过相对SE(3)映射与One Euro滤波形成末端目标；连续IK结合关节限位、碰撞与输出可行性检查，生成 `AcceptedArmTarget`。

Clutch释放后保持，重新按下重建参考；输入过期进入HOLD。输入层负责解释操作者意图，并将带来源时间和接管代次的目标交给设备层。

[遥操作：输入、参考映射与滤波公式](src/teleoperation/)

### 机械臂控制：从关节目标到 EDG 周期指令

原生工作进程消费六关节绝对目标，以最后实际发出位置为起点衔接新目标，再按8 ms配置周期执行 `edg_servo_j`。控制记录关联重采样比例、目标序号、命令运动学和实测关节；异步健康监控负责控制器状态查询。

模型动作时钟、关节发送周期与DH总线交易分别调度。目标来源时间决定重采样线段，实际循环和SDK耗时由运行指标记录。

[机械臂图解：目标替换、重采样与执行时序](native/jaka_servo_worker/)

<a id="dh-control"></a>
### 末端执行器：Trigger门控、异步通信与反馈

DH夹爪通过JAKA末端RS485接入控制会话。Grip授权和机械臂接管状态决定夹爪输出资格，Trigger采用双阈值生成开合目标；目标携带有效期，经Unix数据报送入原生DH异步线程。

- **开合门控**：Trigger达到0.8请求闭合，降至0.2请求张开，中间区域保留原开合状态，减少临界位置反复切换。
- **异步总线通信**：线程消费最新授权目标，对变化的开合目标限频写入，并查询初始化、夹持状态和位置反馈；EDG 关节伺服继续在原生控制线程运行。
- **统一数据语义**：控制器缓存位置进入 `state7`，成功下发的目标进入 `action7`；查询完成、写入完成和相机来源时间共同保留，用于对齐示范与模型执行。

[夹爪图解：迟滞门控、寄存器与状态动作](src/dh_gripper/)

## 快速开始

### 1. 安装

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

设备、RealSense和训练环境配置见 [安装与运行](docs/DH_REPRODUCTION.md)。

### 2. 采集示范

```bash
PYTHON=/path/to/python bash scripts/collect_easy_ready.sh
```

采集入口整合设备检查、录制、结果确认、样本检查和训练数据导出。

### 3. 训练与评估

| 环节 | 入口 |
|---|---|
| ACT首轮训练 | `experiments/act7/train_act7.py` |
| clean58训练 | `experiments/act7/train_act7_clean58.py` |
| 离线评估 | `experiments/act7/eval_act7.py` |
| 模型执行 | `experiments/act7/dh-act7-temporal-v4-20261204/run_trial.sh` |

[ACT实验指南](experiments/act7/README.md) · [运行配置](docs/DH_REPRODUCTION.md#模型执行)

## 数据与训练

### clean58 数据集

| 示范 | 总样本 | 训练／验证 | 视觉输入 | state／action | 数据频率 |
|---:|---:|---:|---|---:|---:|
| 58 episodes | 44,223 | 48／10 episodes | workspace＋wrist RGB | 7／7 | 30 Hz |

7维表示由6个机械臂关节和1个夹爪开合量组成。数据以主机单调时间进行因果匹配，归一化参数从训练集统计生成。

[数据格式与处理](docs/DH_DATASET.md) · [数据清单](datasets/clean58/)

### ACT 训练

<p align="center"><a href="https://tonyzhaozh.github.io/aloha/"><img src="https://tonyzhaozh.github.io/aloha/resources/algo.png" width="100%" alt="ACT 官方网络结构：训练 CVAE 编码器与视觉条件动作片段策略"></a></p>

图：ACT 官方项目页的原始网络图，左侧为训练时的 CVAE 编码器，右侧为条件动作策略。[来源：Zhao et al., RSS 2023](https://tonyzhaozh.github.io/aloha/)。

本项目将工作台、腕部图像和 state7 输入条件策略，联合预测未来 60 步六轴关节与夹爪目标：

$$
\hat A_t=\pi_\theta(I_t^{\mathrm{workspace}},I_t^{\mathrm{wrist}},s_t,z),
\qquad \hat A_t\in\mathbb R^{60\times7}.
$$

训练由动作重建与 KL 正则共同优化；部署时取 $z=0$，动作反归一化后进入绝对时间执行器。

<p align="center"><img src="media/readme/act-training-curves.png" alt="两轮ACT训练与验证曲线"></p>

| 实验 | 训练／验证episode | 总训练更新 | 选用检查点 | 验证集归一化 L1 |
|---|---:|---:|---:|---:|
| ACT首轮 | 43／11 | 100,000 | 60,000 | 0.3453 |
| ACT clean58 | 48／10 | 100,000 | 50,000 | 0.2926 |

clean58使用LeRobot ACT、ResNet-18图像骨干、60步动作片段、batch size 16和学习率 `1e-5`。

[训练配置、指标与检查点记录](results/act7/README.md)

### 异步推理与动作执行

观测端复制双相机图像并组装state7，以原子替换方式发布最新快照；GPU模型进程完成预处理和动作反归一化，输出完整 `[60,7]` 预测片段。执行端按30 Hz动作时钟消费预测，JAKA原生线程按8 ms周期处理关节输出，DH线程独立完成夹爪交易。

V4将预测按观测源时间映射到绝对动作tick，仅融合指向当前时刻的候选。执行模式包含重叠预测时间融合与连续chunk消费／平滑交接，观测年龄、动作范围和原生时序检查贯穿输出路径；日志保存使用的预测步、融合权重、夹爪原始回归值与最终下发值。

[ACT图解：网络接口与动作块时间对齐](experiments/act7/README.md) · [时间融合与控制架构](docs/DH_ARCHITECTURE.md#异步推理与动作时间轴)

### π0.5 / OpenPI LoRA 适配

<p align="center"><a href="https://arxiv.org/html/2504.16054v1#S4"><img src="https://arxiv.org/html/2504.16054v1/Figure_3.png" width="100%" alt="π0.5 官方模型与训练流程：视觉语言条件、连续动作专家与训练组成"></a></p>

图：π0.5 论文 Figure 3，展示官方预训练、后训练及连续动作专家。[来源：Physical Intelligence, 2025](https://arxiv.org/html/2504.16054v1#S4)。本项目由 `pi05_base` 接入任务示范与 LoRA 适配。

DH 任务以双 RGB、7 维实测状态和抓取放置任务文本为条件，使用 16 步绝对动作窗口；状态与动作补齐至模型内部 32 维，输出恢复前 7 维。OpenPI 配置采用 `gemma_2b_lora` 与 `gemma_300m_lora`，训练加载、归一化及保存恢复沿同一数据契约组织。

[DH7 数据转换与微调源码](training/pi05_dh/) · [DH clean58 任务配置](../docs/model-configs/dh-clean58-pi05.json)

## 仓库结构

```text
jaka-dh-project/
├── src/                   # 输入、控制、视觉与episode数据模块
├── native/                # JAKA原生控制工作线程
├── configs/               # 设备与运行配置
├── scripts/               # 采集和设备准备入口
├── tools/                 # 数据检查、导出及开发工具
├── experiments/act7/      # DH7训练、评估与执行器实验
├── datasets/clean58/      # 数据清单、划分和归一化参数
├── results/act7/          # 训练日志、配置与结果
├── media/                 # 模型演示、遥操作视频和调试对照
└── docs/                  # 架构、数据与运行文档
```

[完整文档导航](docs/README.md)

## 遥操作与数据采集

Quest输入驱动JAKA＋DH，双视角记录操作过程。以下示范以 **4倍速** 展示。

<p align="center"><a href="media/teleoperation/four-speed/01_session_20261128_021841_225035_dualview-4x.mp4"><img src="media/teleoperation/four-speed/01_session_20261128_021841_225035_dualview-4x.gif" alt="Quest遥操作双视角示范，4倍速"></a></p>

## ACT真机部署：调试过程与视频对照

视频与动图均以 **4倍速** 展示，左侧为工作台视角，右侧为腕部视角；文中时间按原始记录计。

从双视角观测与7维状态预测动作序列，到将关节和夹爪目标送入真机控制，部署质量同时取决于策略预测、动作消费时序与执行接口。本页围绕五个独立问题，关联现场现象、机制分析、实现修改和验证记录。

### 从策略预测到真机执行

绝对时间对齐决定当前应消费的预测索引；时序融合决定多条已对齐计划的组合方式。前者可能导致动作阶段被跳过，后者可能导致有效运动趋势衰减，因此分别分析。

双视角RGB＋state7 → ACT动作片段 → 绝对时间选择／融合 → DH动作解码 → JAKA／DH执行

ACT预测60步动作，30 Hz动作时钟对应约2秒预测时域；旧记录的查询节奏约10 Hz，JAKA原生 EDG 关节伺服采用8 ms周期。预测长度、查询频率、动作消费步数和底层伺服周期分别描述不同环节。

| 问题层次 | 机制 | 处理重点 |
|---|---|---|
| 动作分块 | 计划后段未被消费 | 保持chunk60，修正执行时刻与索引 |
| 时序融合 | 对齐计划的方向仍可能冲突 | 检查权重、源时域和连续交接 |
| DH接口 | 预测数值与物理命令语义不同 | 投影、二值解码与启动交接 |
| 视觉对位 | 图像投影对齐与真实夹持区域不同 | 双视角消融、抓取阶段TCP评估 |
| 闭环时效 | 观测过期与底层迟到各有触发条件 | 分离观测年龄与控制截止期诊断 |

### 1. Action Chunk：预测时域与执行时域错配

**运行现象**：机械臂能够搬运到放置区域，却持续夹持或局部微调，释放阶段未被有效执行。

**机制分析**：模型每次预测60步动作，在30 Hz动作时钟下覆盖约2秒。旧执行器约10 Hz接收新预测，反复切换到最新计划的前部，旧计划后段尚未到达执行时刻便被覆盖。问题位于预测计划的消费方式，而不是将chunk_size直接解释为连续开环执行2秒。

**工程修改**：保持模型权重与chunk_size=60不变。V4用观测源时间戳建立绝对动作tick，将每个预测点映射到其计划执行时刻；当前tick仅选择覆盖该时刻的有效动作，并对完整7维目标采用一致的时间融合。

**验证结果**：同一批mlRvZUd0历史输入回放中，旧选择器没有张开阈值跨越，V4于16.567秒跨越张开阈值。vRrgl5xM实机指令记录4.833秒闭合、12.100秒张开，视频可见放置与撤离。

#### 预测长度、更新频率与实际执行步数分别定义

chunk_size决定单次预测包含多少个动作；推理频率决定多久更新计划；动作消费策略决定哪些预测真正进入控制链路。例如10 Hz查询与30 Hz动作时钟之间，每次查询间隔仅约3个动作tick，不能据此认定60步计划已被完整执行。

#### 绝对时间索引

统一时间锚点t0，以k(t)=floor((t−t0)×30)得到动作tick。源查询tick为k_i，chunk第h步对应k_i+h；当前tick k只取h_i=k−k_i且0≤h_i<60的预测。历史计划保留原始来源时间，新观测仍受250 ms时效检查约束。

实现与记录：[历史输入回放结果](results/act7/deployment/selector_replay.json) · [绝对时间执行器](experiments/act7/dh-act7-temporal-v4-20261204/act_temporal_executor.py)

<table align="center">
  <tr><th align="center">问题：到盒后持续夹持</th><th align="center">解决：放置、松爪与撤离</th></tr>
  <tr><td align="center"><a href="media/debugging/four-speed/chunk-release-01-4x.mp4"><img src="media/readme/debugging4x/chunk-release-01-4x.gif" alt="问题：到盒后持续夹持"></a></td><td align="center"><a href="media/debugging/four-speed/chunk-release-02-4x.mp4"><img src="media/readme/debugging4x/chunk-release-02-4x.gif" alt="解决：放置、松爪与撤离"></a></td></tr>
  <tr><td align="center">mlRvZUd0 · <a href="media/debugging/four-speed/chunk-release-01-4x.mp4">完整视频</a></td><td align="center">vRrgl5xM · <a href="media/debugging/four-speed/chunk-release-02-4x.mp4">完整视频</a></td></tr>
</table>

### 2. Temporal Ensembling：轨迹冲突与运动方向抵消

**运行现象**：机械臂在目标邻域来回微调，关节目标持续更新，但有效接近位移较小，难以推进到抓取阶段。

**机制分析**：多个重叠计划即使已按同一执行时刻对齐，仍可能给出相反的空间运动趋势。已检查时刻的9个预测来源在TCP Y方向约为-9.6～+10.1 mm，融合后净运动约2 mm。这里的“抵消”指相对当前状态的运动趋势衰减，而不是简单相加正负关节角。

**工程修改**：固定原50k权重和60步预测长度，扫描4种有效源时域与4种融合系数，共16组配置。另实现chunk_commit执行候选：连续消费一条计划，约1秒后启动新旧计划交接，并以400～600 ms的smootherstep完成过渡。

**验证结果**：默认standard的离线TCP示范目标误差均值为22.508 mm、P95为52.119 mm；short1s为21.777 mm、48.551 mm，10段中5段改善。现场确认的徘徊改善对应temporal/standard运行；vRrgl5xM的执行摘要与chunk_commit候选分别记录。视频另展示OI6c5B0G独立运行的连续抓取与搬运。

#### 融合机制与权重方向

融合对象是绝对关节目标：q_bar(t)=Σw_i·q_i(t)，权重归一化后求和为1。为判断抵消，分别计算FK(q_i(t))−FK(q_meas(t))以及FK(q_bar(t))−FK(q_meas(t))，比较各来源与融合结果的TCP运动趋势。当前执行器按预测源由旧到新排列，采用w_i∝exp(−κi)；κ>0时较旧来源权重更大，κ=0表示均匀融合。

#### 参数对照与执行候选分别验证

standard使用源索引0～59、κ=0.01；short1s使用0～29、κ=0.1，两者均保留模型chunk_size=60。0.731 mm是历史输入回放相对示范目标的均值差，配对描述性区间为[−1.983,+0.399] mm。chunk_commit另通过6项边界测试、native假后端正常／过期停止测试及5轮旧日志回放；现有vRrgl5xM视频对应temporal/standard。

<table align="center">
  <tr><th align="center">问题：目标附近反复微调</th><th align="center">解决：连续推进与抓取搬运</th></tr>
  <tr><td align="center"><a href="media/debugging/four-speed/temporal-hovering-01-4x.mp4"><img src="media/readme/debugging4x/temporal-hovering-01-4x.gif" alt="问题：目标附近反复微调"></a></td><td align="center"><a href="media/debugging/four-speed/temporal-hovering-02-4x.mp4"><img src="media/readme/debugging4x/temporal-hovering-02-4x.gif" alt="解决：连续推进与抓取搬运"></a></td></tr>
  <tr><td align="center">pZ7l6WAK · <a href="media/debugging/four-speed/temporal-hovering-01-4x.mp4">完整视频</a></td><td align="center">OI6c5B0G · <a href="media/debugging/four-speed/temporal-hovering-02-4x.mp4">完整视频</a></td></tr>
</table>

### 3. DH动作接口：离散解码、有效域投影与状态交接

**运行现象**：一类运行中策略预测张开但夹爪保持闭合；另一类运行因夹爪回归值轻微越界提前停止。起始夹爪状态也会影响策略能否顺利获得控制。

**机制分析**：策略输出、动作边界和执行器协议是三个不同层次：夹爪回归输出可能略超[0,1]；旧适配层将0.76线性缩放为760，但native异步接口接受-1／0／1000等离散指令；旧启动门槛还要求模型首目标预测张开，混淆了准备状态与策略动作。

**工程修改**：对有限回归值投影到[0,1]，再依据当前二值训练契约以0.5阈值解码开／合命令；分别记录model_action、action与dh_wire_target_permille。准备阶段主动张开空爪，经近期反馈确认后交还策略，取消对模型首目标“必须张开”的要求。

**验证结果**：native假后端验证1000→0→1000指令序列；v3.1启动边界测试通过，vRrgl5xM准备张开约225 ms后获得反馈确认。GQ68qSVx独立运行片段展示释放与撤离。

#### 按数据契约解码动作

有效域投影处理回归数值边界，二值解码处理训练标签到执行器协议的语义转换，两者职责不同。1000→0→1000是底层开—合—开命令验证；原始预测、实际选择动作和报文目标分别留存，便于核对每层转换。

<table align="center">
  <tr><th align="center">问题：夹爪保持原目标</th><th align="center">解决：释放物体并撤离</th></tr>
  <tr><td align="center"><a href="media/debugging/four-speed/dh-wire-command-01-4x.mp4"><img src="media/readme/debugging4x/dh-wire-command-01-4x.gif" alt="问题：夹爪保持原目标"></a></td><td align="center"><a href="media/debugging/four-speed/dh-wire-command-02-4x.mp4"><img src="media/readme/debugging4x/dh-wire-command-02-4x.gif" alt="解决：释放物体并撤离"></a></td></tr>
  <tr><td align="center">5nM7KF0C · <a href="media/debugging/four-speed/dh-wire-command-01-4x.mp4">完整视频</a></td><td align="center">GQ68qSVx · <a href="media/debugging/four-speed/dh-wire-command-02-4x.mp4">完整视频</a></td></tr>
</table>

### 4. 双视角条件策略：抓取区域可观测性与空间对位

**运行现象**：工作台图像中目标与夹爪投影接近对齐，但实际接近与闭合阶段仍存在约1～2 cm的空间偏差。

**机制分析**：工作台视角的二维投影对齐不足以确定目标是否进入两指之间；腕部相机安装位置又限制了关键抓取区域的持续可见性。结合双视角画面、输入消融和TCP空间误差，分析视觉条件策略的对位依据与执行偏差。

**工程修改**：开展双相机输入消融、抓取阶段加权训练和TCP误差评估，检查示范接近轨迹、夹持点及腕部视野覆盖，将视觉输入分析与动作空间诊断关联。

**验证结果**：离线1000步候选在抓取附近样本上的TCP示范目标误差由21.110 mm变为20.646 mm；另附nYOLFP4a独立模型运行的抓取、放置与撤离片段。

#### 视觉诊断与动作空间诊断

相机输入消融用于检查两路视觉是否影响策略输出；TCP评估用于比较预测目标与示范目标。两者与物体在两指之间的实际对位分别考察。1000步加权候选的抓取附近均值误差由21.110降至20.646 mm，但P95由39.86增至44.27 mm，闭合方向与尾部误差共同影响权重选择，因此保留原50k用于后续执行。

<table align="center">
  <tr><th align="center">问题：接近与闭合时发生偏移</th><th align="center">解决：抓取、放置与撤离</th></tr>
  <tr><td align="center"><a href="media/debugging/four-speed/grasp-precision-01-4x.mp4"><img src="media/readme/debugging4x/grasp-precision-01-4x.gif" alt="问题：接近与闭合时发生偏移"></a></td><td align="center"><a href="media/debugging/four-speed/grasp-precision-02-4x.mp4"><img src="media/readme/debugging4x/grasp-precision-02-4x.gif" alt="解决：抓取、放置与撤离"></a></td></tr>
  <tr><td align="center">GlVC1vnZ · <a href="media/debugging/four-speed/grasp-precision-01-4x.mp4">完整视频</a></td><td align="center">nYOLFP4a · <a href="media/debugging/four-speed/grasp-precision-02-4x.mp4">完整视频</a></td></tr>
</table>

### 5. 闭环推理时效：观测新鲜度与控制截止期

**运行现象**：模型执行过程中提前停止，抓取放置动作被打断。

**机制分析**：tg9Fum1F的策略观测年龄达到251.920 ms，超过250 ms门槛；OI6c5B0G则记录native循环完成迟到约42.752 ms。两类中止分别对应观测时效约束和底层控制截止期约束。

**工程修改**：观测以复制快照和原始来源时间进入独立模型进程，执行端按绝对时间消费动作；原生关节、DH通信和健康监控分开调度，并记录观测年龄、循环迟到与SDK耗时。

**验证结果**：vRrgl5xM连续执行29.56秒，原生循环均值8.000002 ms、P99为8.015447 ms；漏截止周期与硬时序超限均为0，视频展示放置、松爪与撤离。

#### 分离推理时效与原生时序

观测年龄按采样源时间计算，预测时域按chunk索引计算，EDG 关节伺服迟到按循环完成时间记录。观测快照、模型进程与原生输出分别运行，结合SDK耗时、missed_deadlines和hard_timing_misses关联中止与正常执行。

[正常执行时序记录](media/debugging/act7-posttraining-summary-20261204/vRrgl5xM/act_dh.native_metrics.json)

<table align="center">
  <tr><th align="center">问题：观测过期停止片段</th><th align="center">解决：连续放置、松爪与撤离</th></tr>
  <tr><td align="center"><a href="media/debugging/four-speed/trial-interruption-01-4x.mp4"><img src="media/readme/debugging4x/trial-interruption-01-4x.gif" alt="问题：观测过期停止片段"></a></td><td align="center"><a href="media/debugging/four-speed/trial-interruption-resolved-4x.mp4"><img src="media/readme/debugging4x/trial-interruption-resolved-4x.gif" alt="解决：连续放置、松爪与撤离"></a></td></tr>
  <tr><td align="center">tg9Fum1F · <a href="media/debugging/four-speed/trial-interruption-01-4x.mp4">完整视频</a></td><td align="center">vRrgl5xM · <a href="media/debugging/four-speed/trial-interruption-resolved-4x.mp4">完整视频</a></td></tr>
</table>

项目维护与演示制作 · [@waker-lin](https://github.com/waker-lin) · [引用信息](../CITATION.cff)
