# Quest 手部输入与 RH56 重定向

Quest 端通过 Meta Interaction SDK 的 `IHand` 取得腕部位姿与手部关节。Unity 发送器从 OpenXR 布局的 26 个关节中选取 21 点；主机统一坐标约定，提取四指屈曲、拇指屈曲与对掌特征，再经标定、接管和驱动层生成 RH56 六通道目标。

```text
Quest / Meta IHand
  → Unity：腕部世界位姿 + 21 点腕局部骨架
  → HTS 协议解析、帧配对与坐标变换
  → 掌局部坐标、关节弯曲与指尖距离
  → 六通道特征标定
  → Clutch 接管、相对目标与连续性约束
  → RH56 通道重排、寄存器转换与 USB / RS485
```

## 1. SDK 26 点如何成为本项目的 21 点

Unity 组件通过 `GetComponent<IHand>()` 订阅 `WhenHandUpdated`，在 `IsTrackedDataValid` 时读取 `GetRootPose()` 与 `GetJointPosesFromWrist()`。当前 Unity 工程启用 `ISDK_OPENXR_HAND`，关节索引采用 OpenXR 26 点布局：掌心为 0，腕为 1，小指尖为 25。发送器选择腕、拇指四点，以及其他四指各四点，按下面的固定顺序组成 21 点骨架。

<p align="center"><img src="https://raw.githubusercontent.com/KhronosGroup/OpenXR-Docs/main/specification/sources/images/ext_hand_tracking_joint_convention.png" alt="OpenXR 官方 26 关节点与关节局部坐标约定"></p>

图：[Khronos OpenXR 官方关节约定](https://registry.khronos.org/OpenXR/specs/1.1-khr/html/xrspec.html#convention-of-hand-joints)，© The Khronos Group，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。图中保留 SDK 原始 26 点编号；下表给出本项目发送的 21 点索引与 SDK 索引之间的对应关系。

| 本项目索引 | 关节名称 | SDK 索引 |
| --- | --- | --- |
| 0 | wrist | 1 |
| 1–4 | thumb_metacarpal / proximal / distal / tip | 2 / 3 / 4 / 5 |
| 5–8 | index_proximal / intermediate / distal / tip | 7 / 8 / 9 / 10 |
| 9–12 | middle_proximal / intermediate / distal / tip | 12 / 13 / 14 / 15 |
| 13–16 | ring_proximal / intermediate / distal / tip | 17 / 18 / 19 / 20 |
| 17–20 | little_proximal / intermediate / distal / tip | 22 / 23 / 24 / 25 |

SDK 掌心以及食指、中指、无名指、小指的掌骨点不进入这条 21 点消息。项目中的 `little` 与 RH56 通道名 `pinky` 指同一根小指。

21 点来自头显 SDK 的手部跟踪结果。Unity 端完成关节选择，主机端负责协议解析、坐标规范化与几何重定向。腕部整体运动供机械臂位姿映射使用，腕局部骨架供手指重定向使用。

源码：[Unity 发送组件](../../integrations/quest_unity/HandLandmarkStreamer.cs) · [21 点名称与协议](hts_protocol.py#L24) · [标准观测结构](hts_canonical.py#L37)

## 2. 消息、坐标与时间

每只手的消息包含两行。`wrist` 为位置与 `xyzw` 四元数，共 7 个数；`landmarks` 为按表中顺序展开的 21 × 3 个坐标。调试元数据开启时，两行共用同一个帧号 `f` 和发送端单调时间 `t`。

```text
Right wrist | f = 123 | t = ...:, x, y, z, qx, qy, qz, qw
Right landmarks | f = 123 | t = ...:, x0, y0, z0, ..., x20, y20, z20
```

`GetRootPose()` 给出 Unity 世界中的腕部位姿；`GetJointPosesFromWrist()` 给出以腕为原点和朝向的关节坐标。SDK 的腕局部空间采用统一手尺度；本发送器保持该空间的坐标，几何特征通过掌部长度或角度归一化。个体世界尺寸的恢复对应 SDK 的 `IHand.Scale`。

Unity 的左手坐标约定转换为项目的 OpenXR 风格右手约定。设 $S=\mathrm{diag}(1,1,-1)$，则：

$$
p'=Sp=(x,y,-z)^T,\qquad R'=SRS.
$$

对于 `xyzw` 四元数，对应实现为：

$$
(q_x,q_y,q_z,q_w)\mapsto(-q_x,-q_y,q_z,q_w).
$$

这一变换同时用于腕部位姿与腕局部关节点。解析器检查浮点数有限性、7 / 63 维长度与四元数范数；组帧器要求同手的腕部和骨架成对出现，存在元数据时还核对帧号与发送时间。

主机用 `host_receive_monotonic_ns` 判断新鲜度，默认阈值为 250 ms。发送端 `t` 表示 Unity 构包时的单调时间，用于来源记录与同包配对；跨设备新鲜度计算使用主机时钟。规范化观测结合消息完整性与接收年龄生成跟踪有效性，`tracking_confidence` 保持为空；后文的 `pinch_confidence` 则由几何关系计算。

源码：[协议校验](hts_protocol.py#L111) · [组帧与新鲜度](hts_canonical.py#L174) · [Unity → OpenXR 位姿](frames.py#L90)

## 3. 建立掌局部坐标

以下 $p_i$ 均指经过坐标规范化的腕局部关节点，$C(x)=\min(1,\max(0,x))$ 表示截断到 $[0,1]$。

<p align="center"><a href="https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker"><img src="https://developers.google.com/static/edge/mediapipe/images/solutions/diagrams/hand_landmarks.svg" width="420" alt="21 点手部拓扑与索引，腕部为 0，五指尖分别为 4、8、12、16、20"></a></p>

图：21 点手部拓扑与编号，Google MediaPipe [官方文档原图](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker)。该编号用于对照以下掌部向量、指链和指尖距离；项目的 21 点输入由前述 Meta `IHand` 关节选择得到。

以食指根部 5 指向小指根部 17 作为掌横向，以腕 0 指向中指根部 9 作为掌前向。通过正交化建立右手掌坐标：

$$
W=\|p_{17}-p_5\|,\qquad e_a=\frac{p_{17}-p_5}{W},
$$

$$
v=p_9-p_0,\qquad
e_f=\frac{v-(v^Te_a)e_a}{\|v-(v^Te_a)e_a\|},\qquad
e_n=\frac{e_a\times e_f}{\|e_a\times e_f\|}.
$$

实现最后再由法向与横向恢复单位前向，完成正交化：

$$
e_f=\frac{e_n\times e_a}{\|e_n\times e_a\|}.
$$

$W$ 是用于拇指对掌的掌宽。捏合距离使用腕至中指根部的长度：

$$
L=\max\!\left(\|p_9-p_0\|,10^{-6}\right).
$$

两种尺度分别用于横向对掌与指尖接近关系。

源码：[掌局部坐标](../quest_jaka_sim/hand_retarget.py#L998)

## 4. 四指：屈曲特征、MCP 补充与标定

四条手指链依次为 `(5,6,7,8)`、`(9,10,11,12)`、`(13,14,15,16)`、`(17,18,19,20)`。对一条链 $(a,b,c,d)$，首先由两个内部夹角得到指间关节的弯曲量：

$$
\theta(a,b,c)=\arccos\frac{(a-b)^T(c-b)}{\|a-b\|\|c-b\|},
\qquad
d_f=C\!\left(\frac{\pi-\theta(a,b,c)+\pi-\theta(b,c,d)}{\pi}\right).
$$

再以近节方向 $b-a$ 与腕至中指根部方向 $v=p_9-p_0$ 的夹角补充 MCP 屈曲。当前参数为权重 $w=0.15$、死区 $\delta=0.15$：

$$
m_0=C\!\left(\frac{\arccos\frac{(b-a)^Tv}{\|b-a\|\|v\|}}{\pi/2}\right),\quad
m=C\!\left(\frac{m_0-\delta}{1-\delta}\right),\quad
r_f=C\bigl(d_f+w\,m(1-d_f)\bigr).
$$

MCP 项在指间屈曲尚未饱和的区间增加贡献。每指随后通过各自张开／闭合端点和指数曲线映射：

$$
u_f=\left[C\!\left(\frac{r_f-r_f^{\mathrm{open}}}{r_f^{\mathrm{closed}}-r_f^{\mathrm{open}}}\right)\right]^{\gamma_f}.
$$

| 通道 | 张开特征 | 闭合特征 | $\gamma_f$ |
| --- | --- | --- | --- |
| index | 0.051979 | 0.920303 | 1.0 |
| middle | 0.055232 | 0.883532 | 1.0 |
| ring | 0.035240 | 0.876213 | 1.0 |
| pinky | 0.089340 | 0.898434 | 1.0 |

源码：[手指链与特征组合](../quest_jaka_sim/hand_retarget.py#L936) · [角度特征](../quest_jaka_sim/hand_retarget.py#L1105) · [MCP 补充](../quest_jaka_sim/hand_retarget.py#L1140) · [端点标定](../quest_jaka_sim/hand_retarget.py#L379)

## 5. 拇指：屈曲、捏合辅助与对掌

拇指分成 `thumb_close` 与 `thumb_lateral` 两个通道。前者描述拇指弯曲，后者描述拇指向小指侧的对掌运动。

**屈曲与捏合辅助。** 拇指链 `(1,2,3,4)` 的两个角度产生总弯曲 $B$，按当前 0.60–1.47 rad 的范围标定：

$$
b=C\!\left(\frac{B-0.60}{1.47-0.60}\right).
$$

以拇指尖 4 到其他四指尖的距离计算捏合接近程度：

$$
\rho_i=\frac{\|p_4-p_i\|}{L},\quad
s_i=C\!\left(\frac{0.55-\rho_i}{0.55-0.20}\right),\quad
s=\max_{i\in\{8,12,16,20\}}s_i.
$$

当前闭合通道以弯曲为主，仅在捏合特征强于弯曲特征时增加辅助：

$$
u_{\mathrm{thumb\_close}}=C\bigl(b+0.4\max(0,s-b)\bigr).
$$

**对掌。** 将拇指根部到指尖的向量投影至掌横向，并除以掌宽：

$$
r_{\mathrm{lat}}=\frac{(p_4-p_1)^Te_a}{W\,s_{\mathrm{palm}}}.
$$

当前 $s_{\mathrm{palm}}=1$，使用三个实测锚点作分段线性插值：

$$
(-1.137268,0)\;\rightarrow\;(-0.339631,0.90)\;\rightarrow\;(0.060326,1).
$$

**捏合意图。** 状态检测器结合拇指至食指／中指距离、食指至中指距离以及手指屈曲量识别 `index`、`middle` 和 `tripod`。进入和退出使用不同阈值；例如拇指至手指的距离阈值为 0.15 / 0.22 个掌长，避免临界姿态反复切换。`pinch_confidence` 表示这些几何条件的满足程度。当前配置保持连续几何目标，`pinch_pose_blending.enabled` 为 `false`。

源码：[捏合距离与拇指特征](../quest_jaka_sim/hand_retarget.py#L795) · [对掌插值](../quest_jaka_sim/hand_retarget.py#L1040) · [拇指闭合公式](../quest_jaka_sim/hand_retarget.py#L1114) · [捏合意图](../quest_jaka_sim/hand_retarget.py#L428) · [实际标定参数](../../configs/hand/quest_rh56_real_retarget.yaml)

## 6. 规范输出与接管参考

重定向器输出的规范顺序为：

```text
index, middle, ring, pinky, thumb_close, thumb_lateral
```

遥操作会话在 Grip 按下边沿记录人手特征参考 $f_0$。连续操作以参考目标加特征增量构成请求：

$$
u_j^{\mathrm{request}}=u_j^{\mathrm{reference}}+g_j\,D_j(f_j-f_{0,j}),
$$

其中 $D_j$ 为通道死区，$g_j$ 为增益；随后进行范围与连续性约束。`align_on_grip` 开启时，参考目标对齐当前 Quest 手型；该配置还可将食指捏合关系对齐已验证的手型。

规范目标提交给驱动工作线程。设备侧的[实测手型激活](../rh56_driver/README.md#4-从实测手型激活控制)、[通道重排与寄存器转换](../rh56_driver/README.md#2-通道重排开合方向与反馈逆变换)集中在驱动模块说明。

源码：[接管参考捕获](../quest_jaka_sim/smooth_session.py#L1353) · [特征增量到请求目标](../quest_jaka_sim/smooth_session.py#L1466) · [规范目标提交](../quest_jaka_sim/smooth_session.py#L1609)

## 7. Clutch、断流与重新接管

控制器以独立 `CTRL` 消息携带 `session`、`seq`、`t_ns`、连接／活跃／跟踪状态以及 `index`、`grip` 两路模拟输入。左手控制器的 Index Trigger 管理机械臂接管，Grip 管理灵巧手接管。

模拟输入采用 0.75 按下、0.55 释放的迟滞阈值。启动或控制器会话变化后，需要先观察到有效释放，再接受新的按下边沿。机械臂接管捕获新的参考位姿；手部接管更新人手特征参考，并请求驱动激活。控制器断流时转入保持，恢复后通过释放—按下重新接管。

手部骨架的新鲜度与控制器独立判断。当前会话在 Grip 保持过程中遇到短暂骨架失效时冻结手目标，重新接管时重新核对骨架与实测状态。输入的新鲜度、接管状态、目标与反馈分别记录，便于区分跟踪变化、目标生成和设备执行。

源码：[CTRL 协议](controller_protocol.py#L19) · [控制器与输入资格](controller_provider.py#L261) · [迟滞与接管状态](clutch.py#L50) · [会话中的臂手接管](../quest_jaka_sim/smooth_session.py#L569)

## 源码导航

| 阶段 | 文件 |
| --- | --- |
| Quest 端读取与发送 | [HandLandmarkStreamer.cs](../../integrations/quest_unity/HandLandmarkStreamer.cs) |
| HTS 21 点消息与关节名 | [hts_protocol.py](hts_protocol.py) |
| 完整观测、配对与新鲜度 | [hts_canonical.py](hts_canonical.py) |
| 坐标变换 | [frames.py](frames.py) |
| 控制器消息与会话 | [controller_protocol.py](controller_protocol.py)、[controller_provider.py](controller_provider.py) |
| Clutch 接管 | [clutch.py](clutch.py) |
| 几何特征与六通道重定向 | [hand_retarget.py](../quest_jaka_sim/hand_retarget.py) |
| 参考捕获与目标更新 | [smooth_session.py](../quest_jaka_sim/smooth_session.py) |
| 六通道驱动与反馈 | [rh56_driver](../rh56_driver/) |
| 机械臂与灵巧手物理入口 | [quest_jaka_hardware.py](../../tools/quest_jaka_hardware.py) |

[Quest 接入说明](../../docs/RH56_ENGINEERING.md#quest-input) · [传输协议](../../docs/motion_input/QUEST_CONTROLLER_TRANSPORT_HOST.md) · [灵巧手控制](../rh56_driver/)
