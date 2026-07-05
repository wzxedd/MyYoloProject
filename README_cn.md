# RDK X5 YOLO 密封圈智能分拣系统

本项目面向密封圈生产与检测场景，基于地瓜机器人 RDK X5 平台构建一套集图像采集、YOLO 目标检测、BPU 边缘推理、AI 边缘融合决策、光电触发、输送控制和板端实时监控于一体的智能分拣系统。

系统已完成 YOLO 模型训练、ONNX 导出、RDK X5 BPU `.bin` 模型转换，并已部署到板端运行。

## 1. 核心功能

- 使用 YOLO 检测密封圈类别，支持黑色密封圈、缺陷密封圈、普通密封圈三类识别。
- 使用 RDK X5 BPU `.bin` 模型进行板端边缘推理，降低 CPU 负载并提升实时性。
- 支持 MIPI 摄像头采集与板端 Web 实时预览。
- 支持光电传感器门控、触发线判断、目标跟踪和执行机构输出。
- 新增 AI 边缘融合算法，综合检测置信度、跟踪稳定性、触发线距离和传感器状态进行分拣决策。
- 支持本地模拟运行、ONNX CPU 推理、RDK X5 板端部署与实时监控。

## 2. 目录结构

```text
.
├── main_control.py                  # 本地主控入口，含检测、跟踪、融合决策和执行输出
├── hardware_io.py                   # 光电传感器、电机、继电器等硬件 IO 封装
├── actuator.py                      # 执行机构 TCP / 模拟输出
├── robot_mapper.py                  # 图像坐标到执行坐标映射
├── camera_rdk_mipi.py               # RDK X5 MIPI 摄像头封装
├── train_yolo.py                    # YOLO 训练入口
├── export_yolov8.py                 # YOLO 权重导出 ONNX
├── utils/
│   ├── onnx_utils.py                # YOLO ONNX 预处理、后处理、NMS
│   ├── tracker.py                   # 轻量目标跟踪
│   └── edge_fusion.py               # AI 边缘融合算法
├── scripts/
│   ├── split_yolo_dataset.py        # 数据集划分脚本
│   └── rdk/                         # RDK X5 板端部署、启动、监控脚本
├── models/                          # 已整理的模型文件，含 .bin / ONNX / PT
├── rdkx5_deploy/                    # 板端部署目录
└── AI边缘融合算法说明.txt             # 融合算法说明文档
```

## 3. 模型训练与转换状态

当前模型链路已完成：

| 阶段 | 状态 | 说明 |
|---|---|---|
| 数据集整理 | 已完成 | 训练集 48 张，验证集 12 张 |
| YOLO 微调训练 | 已完成 | 训练 50 轮 |
| ONNX 导出 | 已完成 | 用于模型转换与普通推理验证 |
| RDK X5 BPU `.bin` 转换 | 已完成 | 可在板端进行 BPU 推理 |
| RDK X5 板端部署 | 已完成 | 已接入板端推理服务与监控流程 |

主要训练指标：

| 指标 | 数值 |
|---|---:|
| Precision | 0.988 |
| Recall | 0.889 |
| mAP50 | 0.885 |
| mAP50-95 | 0.885 |

## 4. AI 边缘融合算法

AI 边缘融合算法位于：

```text
utils/edge_fusion.py
```

算法不是替代 YOLO 检测模型，而是在检测和跟踪之后，对多源信息进行融合评分，决定是否触发分拣动作。

### 4.1 融合输入

- **检测置信度**：YOLO 输出的目标置信度。
- **跟踪稳定性**：同一目标连续被跟踪的帧数。
- **触发线距离**：目标中心越过触发线后的归一化距离。
- **传感器门控**：光电传感器及保持时间形成的到位许可状态。

### 4.2 默认权重

| 融合因子 | 默认权重 |
|---|---:|
| 检测置信度 | 0.55 |
| 跟踪稳定性 | 0.20 |
| 触发线距离 | 0.15 |
| 传感器门控 | 0.10 |

### 4.3 触发条件

系统满足以下条件时触发分拣：

1. 目标中心已越过触发线。
2. 目标连续跟踪帧数达到最小稳定帧数。
3. 传感器门控处于打开状态。
4. 融合分数达到设定阈值。

推荐初始参数：

```bash
--fusion-mode score
--fusion-threshold 0.65
--fusion-min-track-hits 2
--fusion-trigger-band 0.20
```

如果现场出现漏抓，可将 `fusion-threshold` 降至 `0.55`；如果出现误抓，可升至 `0.75`。

## 5. 本地模拟运行

无摄像头时可使用模拟检测验证主控链路：

```bash
python main_control.py ^
  --simulate-detections ^
  --simulate-actuator ^
  --disable-bridge ^
  --no-display ^
  --max-frames 80 ^
  --trigger-y 0.30
```

输出中应能看到带 `edge_fusion` 字段的抓取命令。

## 6. RDK X5 板端运行

板端主要脚本位于：

```text
scripts/rdk/
```

常用脚本：

| 脚本 | 作用 |
|---|---|
| `rdk_grasp_service.sh` | 启动/停止板端视觉抓取与分拣服务 |
| `run_grasp_bpu_8090.sh` | 启动 BPU 推理与 8090 Web 服务 |
| `rdk_realtime_monitor.sh` | 启动板端实时监控 |
| `deploy_rdkx5.ps1` | 从 Windows 侧辅助部署到 RDK X5 |
| `install_offline_service.sh` | 安装离线运行服务 |

示例启动：

```bash
scripts/rdk/rdk_grasp_service.sh start
scripts/rdk/rdk_grasp_service.sh status
scripts/rdk/rdk_grasp_service.sh logs
```

浏览器访问板端监控页面：

```text
http://板端IP:8090/
```

## 7. `.bin` 模型与部署文件

重点整理文件夹中已包含：

```text
models/
rdkx5_deploy/
```

说明：

- `models/`：保存已转换的 RDK X5 BPU `.bin` 模型和归档模型。
- `rdkx5_deploy/`：保存板端部署所需模型和配置。
- `.bin` 模型用于 RDK X5 BPU 实时推理。

## 8. 重点代码文件

| 文件 | 说明 |
|---|---|
| `main_control.py` | 本地主控逻辑，已接入 AI 边缘融合算法 |
| `utils/edge_fusion.py` | AI 边缘融合算法核心实现 |
| `utils/onnx_utils.py` | YOLO ONNX 推理预处理和后处理 |
| `utils/tracker.py` | 目标跟踪 |
| `camera_rdk_mipi.py` | RDK X5 MIPI 摄像头封装 |
| `hardware_io.py` | 传感器和电机 IO |
| `scripts/rdk/vision_grasp_service.py` | 板端视觉抓取/分拣服务 |
| `scripts/rdk/rdk_mipi_detect_preview.py` | 板端 MIPI + 检测预览 |
| `scripts/rdk/rdk_realtime_monitor.py` | 板端实时监控 |

## 9. 交付状态

- YOLO 训练：已完成
- ONNX 导出：已完成
- RDK X5 BPU `.bin` 转换：已完成
- 板端部署：已完成
- AI 边缘融合算法：已完成
- 重点代码整理：已完成

## 10. 建议后续优化

- 增加缺陷类样本，提高 `defect` 类召回率。
- 增加速度闭环或编码器输入，使触发时序与传送带速度联动。
- 增加异常图片自动保存和批次统计。
- 将 AI 边缘融合参数做成 Web 页面可配置项。
- 对 `.bin` 模型进行不同输入尺寸和阈值组合的现场压测。
