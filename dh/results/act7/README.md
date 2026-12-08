# ACT训练结果

两轮实验均在NVIDIA Thor上完成100,000次训练更新。根据验证集指标分别选用60k和50k检查点。

| 实验 | 训练／验证episode | 总更新步数 | 选用检查点 | 验证集归一化L1 |
|---|---:|---:|---:|---:|
| ACT首轮 | 43／11 | 100,000 | 60,000 | 0.3453 |
| ACT clean58 | 48／10 | 100,000 | 50,000 | 0.2926 |

![ACT训练与验证曲线](../../media/readme/act-training-curves.png)

图中分别展示每轮实验的训练L1和验证L1，横轴为训练更新步数。

## clean58配置

| 参数 | 配置 |
|---|---|
| 策略 | LeRobot ACT 0.6.2 |
| 图像骨干 | ResNet-18，ImageNet预训练 |
| 视觉输入 | workspace、wrist |
| state / action | 7 / 7 |
| 数据频率 | 30 Hz |
| chunk size | 60 |
| batch size | 16 |
| learning rate | 1e-5 |
| weight decay | 1e-4 |
| gradient clipping | 10 |

## 结果文件

每轮目录包含：

- `training_config.json`：模型、优化器、数据与划分配置。
- `metrics.jsonl`：训练、验证与检查点事件。
- `completed.json`：训练完成记录。
- `best_checkpoint.json`：检查点选择与验证指标。
- `normalization_train_only.json`：训练集归一化参数。
- `policy/config.json`：策略模型配置。

模型执行演示见 [ACT抓取放置](../../media/readme/act-pick-and-place.mp4)。
