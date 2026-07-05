#!/usr/bin/env bash
set -euo pipefail

# RDK X5 板端一键启动脚本：MIPI 摄像头 + BPU .bin 模型 + 8090 网页。
# 适用于已经把整个 MyYoloProject 上传到板端后的目录。

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"

export MODEL="${MODEL:-dist/rdkx5_deploy/config/mifengq_best_rdkx5.bin}"
export BACKEND="${BACKEND:-bpu}"
export CLASSES="${CLASSES:-dist/rdkx5_deploy/config/custom.list}"
export PORT="${PORT:-8090}"

# 沿用前面已经验证过的 cam2 / MIPI 参数。
export MIPI_PIPE_ID="${MIPI_PIPE_ID:-1}"
export MIPI_CHANNEL="${MIPI_CHANNEL:-2}"
export MIPI_VIDEO_INDEX="${MIPI_VIDEO_INDEX:--1}"
export MIPI_SENSOR_WIDTH="${MIPI_SENSOR_WIDTH:-1920}"
export MIPI_SENSOR_HEIGHT="${MIPI_SENSOR_HEIGHT:-1080}"
export MIPI_WIDTH="${MIPI_WIDTH:-640}"
export MIPI_HEIGHT="${MIPI_HEIGHT:-480}"
export MIPI_FPS="${MIPI_FPS:--1}"

# 新上传的 .bin 量化后置信度偏低，先用调试阈值保证板端能看到候选框；重做量化后再上调。
export CONF="${CONF:-0.01}"
export DETECT_INTERVAL="${DETECT_INTERVAL:-1}"
export MAX_TARGETS="${MAX_TARGETS:-3}"

exec scripts/rdk/rdk_grasp_service.sh restart
