# 外部依赖

LeRobot与OpenPI通过 `.gitmodules` 和固定gitlink管理，初始化使用 `git submodule update --init --recursive`。ACT训练使用LeRobot；其余现有适配代码保留在各自模块中。

JAKA SDK由用户依厂商协议安装到 `third_party/jaka_sdk/v2.2.7/`，厂商库和示例不随本仓库分发。RH56当前驱动由 `src/rh56_driver/` 实现。

模型资产的许可证随 `assets/correll_rh56dfx/LICENSE` 保留，其他声明见根目录 `THIRD_PARTY_NOTICES.md`。
