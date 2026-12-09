# ACT真机部署：调试过程与视频对照

视频与动图均以 **4倍速** 展示，左侧为工作台视角，右侧为腕部视角；文中时间按原始记录计。

从双视角观测与7维状态预测动作序列，到将关节和夹爪目标送入真机控制，部署质量同时取决于策略预测、动作消费时序与执行接口。本页围绕五个独立问题，关联现场现象、机制分析、实现修改和验证记录。

## 从策略预测到真机执行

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

## 1. Action Chunk：预测时域与执行时域错配

**运行现象**：机械臂能够搬运到放置区域，却持续夹持或局部微调，释放阶段未被有效执行。

**机制分析**：模型每次预测60步动作，在30 Hz动作时钟下覆盖约2秒。旧执行器约10 Hz接收新预测，反复切换到最新计划的前部，旧计划后段尚未到达执行时刻便被覆盖。问题位于预测计划的消费方式，而不是将chunk_size直接解释为连续开环执行2秒。

**工程修改**：保持模型权重与chunk_size=60不变。V4用观测源时间戳建立绝对动作tick，将每个预测点映射到其计划执行时刻；当前tick仅选择覆盖该时刻的有效动作，并对完整7维目标采用一致的时间融合。

**验证结果**：同一批mlRvZUd0历史输入回放中，旧选择器没有张开阈值跨越，V4于16.567秒跨越张开阈值。vRrgl5xM实机指令记录4.833秒闭合、12.100秒张开，视频可见放置与撤离。

### 预测长度、更新频率与实际执行步数分别定义

chunk_size决定单次预测包含多少个动作；推理频率决定多久更新计划；动作消费策略决定哪些预测真正进入控制链路。例如10 Hz查询与30 Hz动作时钟之间，每次查询间隔仅约3个动作tick，不能据此认定60步计划已被完整执行。

### 绝对时间索引

统一时间锚点t0，以k(t)=floor((t−t0)×30)得到动作tick。源查询tick为k_i，chunk第h步对应k_i+h；当前tick k只取h_i=k−k_i且0≤h_i<60的预测。历史计划保留原始来源时间，新观测仍受250 ms时效检查约束。

实现与记录：[历史输入回放结果](../results/act7/deployment/selector_replay.json) · [绝对时间执行器](../experiments/act7/dh-act7-temporal-v4-20261204/act_temporal_executor.py)

<table align="center">
  <tr><th align="center">问题：到盒后持续夹持</th><th align="center">解决：放置、松爪与撤离</th></tr>
  <tr><td align="center"><a href="../media/debugging/four-speed/chunk-release-01-4x.mp4"><img src="../media/readme/debugging4x/chunk-release-01-4x.gif" alt="问题：到盒后持续夹持"></a></td><td align="center"><a href="../media/debugging/four-speed/chunk-release-02-4x.mp4"><img src="../media/readme/debugging4x/chunk-release-02-4x.gif" alt="解决：放置、松爪与撤离"></a></td></tr>
  <tr><td align="center">mlRvZUd0 · <a href="../media/debugging/four-speed/chunk-release-01-4x.mp4">完整视频</a></td><td align="center">vRrgl5xM · <a href="../media/debugging/four-speed/chunk-release-02-4x.mp4">完整视频</a></td></tr>
</table>

## 2. Temporal Ensembling：轨迹冲突与运动方向抵消

**运行现象**：机械臂在目标邻域来回微调，关节目标持续更新，但有效接近位移较小，难以推进到抓取阶段。

**机制分析**：多个重叠计划即使已按同一执行时刻对齐，仍可能给出相反的空间运动趋势。已检查时刻的9个预测来源在TCP Y方向约为-9.6～+10.1 mm，融合后净运动约2 mm。这里的“抵消”指相对当前状态的运动趋势衰减，而不是简单相加正负关节角。

**工程修改**：固定原50k权重和60步预测长度，扫描4种有效源时域与4种融合系数，共16组配置。另实现chunk_commit执行候选：连续消费一条计划，约1秒后启动新旧计划交接，并以400～600 ms的smootherstep完成过渡。

**验证结果**：默认standard的离线TCP示范目标误差均值为22.508 mm、P95为52.119 mm；short1s为21.777 mm、48.551 mm，10段中5段改善。现场确认的徘徊改善对应temporal/standard运行；vRrgl5xM的执行摘要与chunk_commit候选分别记录。视频另展示OI6c5B0G独立运行的连续抓取与搬运。

### 融合机制与权重方向

融合对象是绝对关节目标：q_bar(t)=Σw_i·q_i(t)，权重归一化后求和为1。为判断抵消，分别计算FK(q_i(t))−FK(q_meas(t))以及FK(q_bar(t))−FK(q_meas(t))，比较各来源与融合结果的TCP运动趋势。当前执行器按预测源由旧到新排列，采用w_i∝exp(−κi)；κ>0时较旧来源权重更大，κ=0表示均匀融合。

### 参数对照与执行候选分别验证

standard使用源索引0～59、κ=0.01；short1s使用0～29、κ=0.1，两者均保留模型chunk_size=60。0.731 mm是历史输入回放相对示范目标的均值差，配对描述性区间为[−1.983,+0.399] mm。chunk_commit另通过6项边界测试、native假后端正常／过期停止测试及5轮旧日志回放；现有vRrgl5xM视频对应temporal/standard。

<table align="center">
  <tr><th align="center">问题：目标附近反复微调</th><th align="center">解决：连续推进与抓取搬运</th></tr>
  <tr><td align="center"><a href="../media/debugging/four-speed/temporal-hovering-01-4x.mp4"><img src="../media/readme/debugging4x/temporal-hovering-01-4x.gif" alt="问题：目标附近反复微调"></a></td><td align="center"><a href="../media/debugging/four-speed/temporal-hovering-02-4x.mp4"><img src="../media/readme/debugging4x/temporal-hovering-02-4x.gif" alt="解决：连续推进与抓取搬运"></a></td></tr>
  <tr><td align="center">pZ7l6WAK · <a href="../media/debugging/four-speed/temporal-hovering-01-4x.mp4">完整视频</a></td><td align="center">OI6c5B0G · <a href="../media/debugging/four-speed/temporal-hovering-02-4x.mp4">完整视频</a></td></tr>
</table>

## 3. DH动作接口：离散解码、有效域投影与状态交接

**运行现象**：一类运行中策略预测张开但夹爪保持闭合；另一类运行因夹爪回归值轻微越界提前停止。起始夹爪状态也会影响策略能否顺利获得控制。

**机制分析**：策略输出、动作边界和执行器协议是三个不同层次：夹爪回归输出可能略超[0,1]；旧适配层将0.76线性缩放为760，但native异步接口接受-1／0／1000等离散指令；旧启动门槛还要求模型首目标预测张开，混淆了准备状态与策略动作。

**工程修改**：对有限回归值投影到[0,1]，再依据当前二值训练契约以0.5阈值解码开／合命令；分别记录model_action、action与dh_wire_target_permille。准备阶段主动张开空爪，经近期反馈确认后交还策略，取消对模型首目标“必须张开”的要求。

**验证结果**：native假后端验证1000→0→1000指令序列；v3.1启动边界测试通过，vRrgl5xM准备张开约225 ms后获得反馈确认。GQ68qSVx独立运行片段展示释放与撤离。

### 按数据契约解码动作

有效域投影处理回归数值边界，二值解码处理训练标签到执行器协议的语义转换，两者职责不同。1000→0→1000是底层开—合—开命令验证；原始预测、实际选择动作和报文目标分别留存，便于核对每层转换。

<table align="center">
  <tr><th align="center">问题：夹爪保持原目标</th><th align="center">解决：释放物体并撤离</th></tr>
  <tr><td align="center"><a href="../media/debugging/four-speed/dh-wire-command-01-4x.mp4"><img src="../media/readme/debugging4x/dh-wire-command-01-4x.gif" alt="问题：夹爪保持原目标"></a></td><td align="center"><a href="../media/debugging/four-speed/dh-wire-command-02-4x.mp4"><img src="../media/readme/debugging4x/dh-wire-command-02-4x.gif" alt="解决：释放物体并撤离"></a></td></tr>
  <tr><td align="center">5nM7KF0C · <a href="../media/debugging/four-speed/dh-wire-command-01-4x.mp4">完整视频</a></td><td align="center">GQ68qSVx · <a href="../media/debugging/four-speed/dh-wire-command-02-4x.mp4">完整视频</a></td></tr>
</table>

## 4. 双视角条件策略：抓取区域可观测性与空间对位

**运行现象**：工作台图像中目标与夹爪投影接近对齐，但实际接近与闭合阶段仍存在约1～2 cm的空间偏差。

**机制分析**：工作台视角的二维投影对齐不足以确定目标是否进入两指之间；腕部相机安装位置又限制了关键抓取区域的持续可见性。结合双视角画面、输入消融和TCP空间误差，分析视觉条件策略的对位依据与执行偏差。

**工程修改**：开展双相机输入消融、抓取阶段加权训练和TCP误差评估，检查示范接近轨迹、夹持点及腕部视野覆盖，将视觉输入分析与动作空间诊断关联。

**验证结果**：离线1000步候选在抓取附近样本上的TCP示范目标误差由21.110 mm变为20.646 mm；另附nYOLFP4a独立模型运行的抓取、放置与撤离片段。

### 视觉诊断与动作空间诊断

相机输入消融用于检查两路视觉是否影响策略输出；TCP评估用于比较预测目标与示范目标。两者与物体在两指之间的实际对位分别考察。1000步加权候选的抓取附近均值误差由21.110降至20.646 mm，但P95由39.86增至44.27 mm，闭合方向与尾部误差共同影响权重选择，因此保留原50k用于后续执行。

<table align="center">
  <tr><th align="center">问题：接近与闭合时发生偏移</th><th align="center">解决：抓取、放置与撤离</th></tr>
  <tr><td align="center"><a href="../media/debugging/four-speed/grasp-precision-01-4x.mp4"><img src="../media/readme/debugging4x/grasp-precision-01-4x.gif" alt="问题：接近与闭合时发生偏移"></a></td><td align="center"><a href="../media/debugging/four-speed/grasp-precision-02-4x.mp4"><img src="../media/readme/debugging4x/grasp-precision-02-4x.gif" alt="解决：抓取、放置与撤离"></a></td></tr>
  <tr><td align="center">GlVC1vnZ · <a href="../media/debugging/four-speed/grasp-precision-01-4x.mp4">完整视频</a></td><td align="center">nYOLFP4a · <a href="../media/debugging/four-speed/grasp-precision-02-4x.mp4">完整视频</a></td></tr>
</table>

## 5. 闭环推理时效：观测新鲜度与控制截止期

**运行现象**：模型执行过程中提前停止，抓取放置动作被打断。

**机制分析**：tg9Fum1F的策略观测年龄达到251.920 ms，超过250 ms门槛；OI6c5B0G则记录native循环完成迟到约42.752 ms。两类中止分别对应观测时效约束和底层控制截止期约束。

**工程修改**：观测以复制快照和原始来源时间进入独立模型进程，执行端按绝对时间消费动作；原生关节、DH通信和健康监控分开调度，并记录观测年龄、循环迟到与SDK耗时。

**验证结果**：vRrgl5xM连续执行29.56秒，原生循环均值8.000002 ms、P99为8.015447 ms；漏截止周期与硬时序超限均为0，视频展示放置、松爪与撤离。

### 分离推理时效与原生时序

观测年龄按采样源时间计算，预测时域按chunk索引计算，EDG 关节伺服迟到按循环完成时间记录。观测快照、模型进程与原生输出分别运行，结合SDK耗时、missed_deadlines和hard_timing_misses关联中止与正常执行。

[正常执行时序记录](../media/debugging/act7-posttraining-summary-20261204/vRrgl5xM/act_dh.native_metrics.json)

<table align="center">
  <tr><th align="center">问题：观测过期停止片段</th><th align="center">解决：连续放置、松爪与撤离</th></tr>
  <tr><td align="center"><a href="../media/debugging/four-speed/trial-interruption-01-4x.mp4"><img src="../media/readme/debugging4x/trial-interruption-01-4x.gif" alt="问题：观测过期停止片段"></a></td><td align="center"><a href="../media/debugging/four-speed/trial-interruption-resolved-4x.mp4"><img src="../media/readme/debugging4x/trial-interruption-resolved-4x.gif" alt="解决：连续放置、松爪与撤离"></a></td></tr>
  <tr><td align="center">tg9Fum1F · <a href="../media/debugging/four-speed/trial-interruption-01-4x.mp4">完整视频</a></td><td align="center">vRrgl5xM · <a href="../media/debugging/four-speed/trial-interruption-resolved-4x.mp4">完整视频</a></td></tr>
</table>
