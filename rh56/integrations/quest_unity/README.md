# Quest Unity 手骨架发送组件

`HandLandmarkStreamer.cs` 是手骨架输入的 Unity 产生端：通过 Meta Interaction SDK 的 `IHand` 读取腕部世界位姿与腕局部关节，从 OpenXR 26 关节选择 21 点，构造 HTS 数据报发送到主机。

组件属于 Unity 工程，依赖 `UnityEngine`、`Oculus.Interaction.Input.IHand` 及工程中的 `AppManager`、`LogManager`。服务器地址与端口从 `AppManager` 配置读取；Unity 的 SDK、场景与工程管理组件由原工程提供。

[21 点映射、坐标约定与 RH56 重定向](../../src/motion_input/README.md) · [HTS 接收协议](../../src/motion_input/hts_protocol.py)

## 源文件

[hand-tracking-streamer / HandLandmarkStreamer.cs](https://github.com/brVrzl/hand-tracking-streamer/blob/b27746d385abfbc72f1a67726f645b6cfd71aa05/hand_tracking_streamer/Assets/Scripts/HandLandmarkStreamer.cs)，版本 `b27746d`。上游工程：[wengmister/hand-tracking-streamer](https://github.com/wengmister/hand-tracking-streamer)。许可保留于 [LICENSE](LICENSE)（Apache-2.0）。
