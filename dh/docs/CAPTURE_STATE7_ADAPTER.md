# 现场 capture 版本的 state7 数据适配

目标工程：`/home/user01/projects/jaka-edg8ms-capture-validated-20261126`。
来源：现场回传 `jaka-capture-current-20261127_093847.tar.gz`。

本包只安装新增入口与数据检查工具，不覆盖原有源码、配置、遥操作程序或二进制。
固定使用已经核对的 worker：

```text
/home/user01/.cache/embodied-hand-lab/state7-native-cache-20261126/jaka_servo_worker
SHA256: 1d44323061b05fd4a90aa197ae1acf6ea90b060bd64a238bc6eb9aaed8406ec7
```

不编译当前 native 源码，不用旧 build 目录 worker 替代。

## 数据

复用原工程 RawEpisodeWriter、因果对齐、验证和 ACT 导出接口。原工程来源：
https://github.com/brVrzl/embodied-hand-lab 。DH profile 为 `jaka_dh_7d_v1`：

```text
state  = [J1..J6 measured rad, DH feedback position / 1000]
action = [J1..J6 accepted target rad, DH successful target / 1000]
DH: 0 = closed, 1 = open
```

DH 使用原 JAKA 连接读取控制器缓存，保存查询时间；设备采样时间不提供，保持
`device_sample_ns=null`、`dh_device_freshness_verified=false`。不以命令冒充实测反馈。

## 安装和离线测试

在本包解压目录运行：

```bash
"$HOME/.venvs/embodied-hand-lab/bin/python" install.py \
  "$HOME/projects/jaka-edg8ms-capture-validated-20261126"
cd "$HOME/projects/jaka-edg8ms-capture-validated-20261126"
bash scripts/test_capture_state7_offline.sh
```

安装器先检查现场快照，对名字冲突拒绝覆盖。安装后重新检查原文件。
Windows 现场回传副本通过73项离线测试；新入口真机采集须现场复核。

## 采集

```bash
cd "$HOME/projects/jaka-edg8ms-capture-validated-20261126"
sudo prlimit --pid "$$" --rtprio=10:10
bash scripts/run_capture_state7_verified.sh
```

使用本工程原遥操作入口、原配置和原EDG兼容库。只在采集时启用指定worker的DH缓存反馈，
不启动第二个JAKA连接。默认60秒，可用 `JAKA_DURATION_SEC=30` 指定30秒，上限60秒。

等待相机、机器人和DH反馈都就绪，操作一次夹爪后`r`回车开始；完成示范后`s`回车。
确认`CAPTURE saved`后`q`回车。中断不自动标记成功。

原始数据：`$HOME/data/jaka_dh_episodes/session_*`，保留视频、时间戳、native cycles、
accepted events、DH反馈、停止原因和实际worker哈希。

## 审核和物化

```bash
# 最近session：只产生未审核候选
bash scripts/prepare_capture_state7.sh

# 人工确认最近session内成功示范完整后：
bash scripts/prepare_capture_state7.sh --reviewed-success
```

第一个参数也可指定session绝对路径。每次在`$HOME/data/jaka_dh_derived`新建独立目录，包含：

- `materialization.json`：逐episode来源、状态、错误和输出。
- `episode_000001/episode-UUID/`：Parquet、对齐视频和audit。
- `episode_000001.hdf5`：仅审核成功后产生。

HDF5：`observations/qpos[N,7]`、`action[N,7]`、`timestamp_ns[N]`、
`observations/images/workspace`、`observations/images/wrist[N,H,W,3]`。
检查全部低维数值、DH范围、时间顺序和两路图像数量。内部缺失会失败并保留报告，不静默删行补零。

本包完成原始采集到逐episode ACT导出；批量数据集划分、归一化统计和训练运行尚未执行。
