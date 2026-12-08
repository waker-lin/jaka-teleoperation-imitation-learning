# ACT契约与时间执行

`act_contract.py`读取检查点的双相机图像键、尺寸、状态／动作维度和预测长度；`act_temporal_executor.py`将完整动作片段映射到绝对执行tick，并保存每个融合贡献者的时间、horizon和权重。

`cli.py`提供离线环境检查、MuJoCo smoke与数据操作入口，`config.py`管理配置加载和校验。

[ACT训练与部署](../../training/act/README.md) · [实机执行器](../../tools/act_physical_rollout.py) · [源码导航](../../docs/RH56_SOURCE_MAP.md)
