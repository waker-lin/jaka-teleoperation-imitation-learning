<h1 align="center">JAKA 机器人遥操作与模仿学习系统</h1>

<p align="center">Quest 遥操作 · 臂手协同 · 双视角示范采集 · 策略训练与真机部署</p>
<p align="center">Python · C++ · PyTorch / LeRobot · OpenPI · MuJoCo</p>

面向 JAKA Mini 2 机械臂与 DH 平行夹爪、RH56 五指灵巧手，搭建从人类示范到策略自主执行的机器人学习系统。Quest 控制器与手部追踪提供运动输入，经位姿映射、连续逆运动学和末端重定向生成控制目标；工作台／腕部双视角图像与臂手状态、动作按时间对齐，形成示范数据，并贯通 ACT 训练、异步推理、动作时序融合和真机执行。

## 项目入口

进入各自的完整 README，查看真机演示、硬件接入、控制实现、数据与训练，以及源码导航。

<table>
  <tr>
    <th width="50%"><a href="dh/README.md">DH 平行夹爪</a></th>
    <th width="50%"><a href="rh56/README.md">RH56 五指灵巧手</a></th>
  </tr>
  <tr>
    <td align="center"><a href="dh/README.md"><img src="dh/media/readme/banner.png" width="100%" alt="JAKA 与 DH 平行夹爪"></a></td>
    <td align="center"><a href="rh56/README.md"><img src="rh56/media/readme/banner.png" width="100%" alt="JAKA 与 RH56 五指灵巧手"></a></td>
  </tr>
  <tr>
    <td>Quest／XRobo 控制器遥操作、双视角示范采集、七维状态与动作建模，以及 ACT 抓取放置与部署调试。</td>
    <td>Quest 手部骨架重定向、六主动通道控制、十二维臂手联合学习，以及 ACT 自主抓瓶与平台放置。</td>
  </tr>
  <tr>
    <td align="center"><a href="dh/README.md"><b>进入 DH 完整项目说明 →</b></a></td>
    <td align="center"><a href="rh56/README.md"><b>进入 RH56 完整项目说明 →</b></a></td>
  </tr>
</table>

[DH 抓取与放置](dh/README.md#演示) · [RH56 多指抓瓶](rh56/README.md)

## 真机调试

[真机调试现象、分析与结果](dh/docs/DH_DEBUGGING.md)

项目维护与演示制作 · [@waker-lin](https://github.com/waker-lin) · [引用信息](CITATION.cff)
