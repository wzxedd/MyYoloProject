# 密封圈分拣系统（RDK X5 + MIPI + YOLOv8）

本项目用于在地瓜机器人 RDK X5 平台上实现密封圈视觉检测、中心定位、坐标换算和分拣控制输出。当前主流程使用 MIPI cam2 / IMX219 摄像头，网页端提供实时预览、三点标定、X/Y/Z 坐标网格、YOLOv8 目标识别和 TCP 坐标输出。

## 核心功能

- RDK X5 MIPI 摄像头实时采集，默认使用 cam2 稳定参数。
- YOLOv8 ONNX 模型实时识别密封圈。
- 在检测框内二次提取密封圈外轮廓与内孔轮廓，自动计算密封圈中心。
- 网页端叠加 X/Y 网格、Z 高度、有效 ROI、目标中心和坐标标签。
- 三点标定将像素坐标换算为外部执行设备坐标。
- 状态面板显示运行状态、标定状态、目标数量、帧序号、实时帧率和异常信息。
- TCP JSON 输出目标坐标、高度和角度，可对接 PLC、机械臂或外部控制器。

## 板端启动

```bash
cd /userdata/rdkstudio/projects/studio-default-project/MyYoloProject
scripts/rdk/rdk_camera_service.sh stop
scripts/rdk/rdk_grasp_service.sh start
```

浏览器访问：

```text
http://板端IP:8090/
```

当前常用地址：

```text
http://192.168.1.58:8090/
http://192.168.128.10:8090/
```

## 常用管理命令

```bash
scripts/rdk/rdk_grasp_service.sh status
scripts/rdk/rdk_grasp_service.sh logs
scripts/rdk/rdk_grasp_service.sh stop
scripts/rdk/rdk_grasp_service.sh start
```

## MIPI 参数

```bash
MIPI_PIPE_ID=1
MIPI_CHANNEL=2
MIPI_VIDEO_INDEX=-1
MIPI_SENSOR_WIDTH=1920
MIPI_SENSOR_HEIGHT=1080
MIPI_WIDTH=640
MIPI_HEIGHT=480
```

这些参数对应当前 RDK X5 + IMX219 MIPI cam2 的实测稳定配置。

## 关键文件

- `scripts/rdk/vision_grasp_service.py`：视觉抓取前端服务，包含网页、MIPI 采集、YOLOv8 推理、坐标换算和 TCP 输出。
- `camera_rdk_mipi.py`：RDK X5 MIPI 摄像头封装。
- `scripts/rdk/rdk_grasp_service.sh`：板端 8090 视觉抓取服务管理脚本。
- `scripts/rdk/rdk_camera_service.sh`：板端 8080 普通预览/检测服务管理脚本。
- `utils/onnx_utils.py`：YOLOv8 ONNX 预处理、后处理和 NMS。
- `docs/VISION_GRASP_FRONTEND_SERVICE.md`：视觉抓取服务说明。

## TCP 输出

启用自动 TCP 输出：

```bash
TCP_ENABLE_FLAG=1 TCP_HOST=192.168.1.100 TCP_PORT=6000 scripts/rdk/rdk_grasp_service.sh start
```

输出为单行 JSON，包含目标类别、置信度、像素坐标、外部设备坐标、Z 高度、角度和中心定位来源。
