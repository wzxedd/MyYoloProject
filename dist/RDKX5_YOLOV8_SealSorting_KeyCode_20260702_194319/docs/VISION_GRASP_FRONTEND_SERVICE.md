# 视觉抓取前端服务说明

本服务用于 RDK X5 平台上的密封圈视觉抓取/分拣前端，保持使用 MIPI
cam2 摄像头，不切换 USB 或 ROS 相机。

## 功能

- MIPI 摄像头实时采集。
- 浏览器端 MJPEG 实时画面。
- 网页端手动录入三点像素坐标与外部设备坐标，自动保存并在下次打开时回填。
- 实时画面叠加 X/Y 网格、Z 高度、有效 ROI 和目标坐标。
- 根据三点标定将像素坐标换算为外部控制设备坐标。
- 使用 YOLOv8 ONNX 模型做实时目标识别。
- 在 YOLOv8 检测框内二次提取密封圈外轮廓和内孔轮廓，自动计算密封圈中心位置。
- 对目标轮廓估算旋转角度。
- 按有效区域和置信度筛选目标。
- 网页状态面板显示运行状态、标定状态、目标数量、帧序号、实时帧率和异常信息。
- 将目标坐标、高度、角度通过 TCP JSON 输出给外部控制设备。

## 启动

```bash
cd /userdata/rdkstudio/projects/studio-default-project/MyYoloProject
chmod +x scripts/rdk/rdk_grasp_service.sh
scripts/rdk/rdk_grasp_service.sh start
```

浏览器打开：

```text
http://板端IP:8090/
```

## TCP 输出

默认不自动发送 TCP。启用自动发送：

```bash
TCP_ENABLE_FLAG=1 TCP_HOST=192.168.1.100 TCP_PORT=6000 scripts/rdk/rdk_grasp_service.sh start
```

输出格式为一行 JSON：

```json
{
  "type": "vision_grasp_targets",
  "timestamp": 1782720000.0,
  "count": 1,
  "targets": [
    {
      "class_id": 0,
      "class_name": "seal",
      "score": 0.91,
      "pixel": {"x": 320.0, "y": 240.0},
      "grasp_pixel": {"x": 320.0, "y": 240.0},
      "ring_center_pixel": {"x": 320.0, "y": 240.0},
      "world": {"x": 12.3, "y": 45.6, "z": 10.0},
      "grasp_world": {"x": 12.3, "y": 45.6, "z": 10.0},
      "ring_center_world": {"x": 12.3, "y": 45.6, "z": 10.0},
      "height": 10.0,
      "angle": 23.5,
      "pose_source": "ring",
      "ring_inner_radius": 18.4,
      "ring_outer_radius": 41.2
    }
  ]
}
```

`pose_source` 用于判断当前抓取点来源：

- `ring`：识别到密封圈内孔，中心定位优先使用环形结构。
- `contour`：未稳定识别内孔，使用目标外轮廓中心。
- `bbox`：轮廓质量不足，回退到 YOLO 检测框中心。

## 关键参数

```bash
MIPI_PIPE_ID=1
MIPI_CHANNEL=2
MIPI_SENSOR_WIDTH=1920
MIPI_SENSOR_HEIGHT=1080
MIPI_WIDTH=640
MIPI_HEIGHT=480
```

以上为当前 RDK X5 + IMX219 MIPI cam2 实测稳定参数。
