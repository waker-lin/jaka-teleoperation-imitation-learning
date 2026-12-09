# DH 仿真与几何资产

`jaka_dh_8ms.xml` 组合 JAKA 六轴模型与 `dh_pge_50_26_proxy.xml`，供 DH 配置中的运动学、碰撞检查与离线仿真使用。机械臂网格位于 `meshes/jaka_minicobo_meshes/`。

DH 模型使用目录尺寸构建平行夹爪代理，包含两指滑动关节、耦合关系和 TCP。安装间隔、指尖形状和惯量分布为模型假设；尺寸及依据记录在 XML 注释中。

`configs/sim/quest_xrobo_dh8.yaml` 指定当前 DH 模型。直接加载可检查模型依赖：

```python
import mujoco
model = mujoco.MjModel.from_xml_path("assets/jaka_dh_8ms.xml")
data = mujoco.MjData(model)
mujoco.mj_step(model, data)
```

目录中的 RH56 模型和标定资产由上游共享代码保留；DH 入口使用上述 DH 配置。第三方资产声明见仓库的 THIRD_PARTY_NOTICES.md。
