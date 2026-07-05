#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"

MODE="${1:-status}"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8080}"
MODEL="${MODEL:-mifengq_best_rdkx5.bin}"
CLASSES="${CLASSES:-dataset/labels/classes.txt}"

# RDK X5 + IMX219 MIPI 软排线摄像头的 cam2 实测稳定参数。
MIPI_PIPE_ID="${MIPI_PIPE_ID:-1}"
MIPI_VIDEO_INDEX="${MIPI_VIDEO_INDEX:--1}"
MIPI_CHANNEL="${MIPI_CHANNEL:-2}"
MIPI_SENSOR_WIDTH="${MIPI_SENSOR_WIDTH:-1920}"
MIPI_SENSOR_HEIGHT="${MIPI_SENSOR_HEIGHT:-1080}"
MIPI_WIDTH="${MIPI_WIDTH:-640}"
MIPI_HEIGHT="${MIPI_HEIGHT:-480}"
MIPI_FPS="${MIPI_FPS:--1}"
JPEG_QUALITY="${JPEG_QUALITY:-80}"
CONF="${CONF:-0.25}"
DETECT_INTERVAL="${DETECT_INTERVAL:-5}"

RUN_DIR="${RUN_DIR:-/tmp/rdk_seal_sorting}"
PID_FILE="$RUN_DIR/camera_service.pid"
MODE_FILE="$RUN_DIR/camera_service.mode"
LOG_FILE="$RUN_DIR/camera_service.log"

mkdir -p "$RUN_DIR"

is_running() {
  if [[ ! -f "$PID_FILE" ]]; then
    return 1
  fi
  local pid
  pid="$(cat "$PID_FILE" 2>/dev/null || true)"
  [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null
}

stop_service() {
  # 预览和识别都会占用 8080 端口，切换模式前先清理旧服务。
  fuser -k "${PORT}/tcp" 2>/dev/null || true
  if is_running; then
    kill "$(cat "$PID_FILE")" 2>/dev/null || true
  fi
  rm -f "$PID_FILE" "$MODE_FILE"
}

wait_for_stream() {
  # /stream.mjpg 探测成功，说明 HTTP 服务和摄像头采集线程都已经工作。
  local i
  for i in $(seq 1 10); do
    if curl --max-time 2 -fs "http://127.0.0.1:${PORT}/stream.mjpg" | head -c 32 >/dev/null; then
      return 0
    fi
    sleep 1
  done
  return 1
}

start_preview() {
  stop_service
  nohup python3 scripts/rdk/rdk_mipi_preview.py \
    --host "$HOST" \
    --port "$PORT" \
    --pipe-id "$MIPI_PIPE_ID" \
    --video-index "$MIPI_VIDEO_INDEX" \
    --fps "$MIPI_FPS" \
    --channel "$MIPI_CHANNEL" \
    --sensor-width "$MIPI_SENSOR_WIDTH" \
    --sensor-height "$MIPI_SENSOR_HEIGHT" \
    --width "$MIPI_WIDTH" \
    --height "$MIPI_HEIGHT" \
    --jpeg-quality "$JPEG_QUALITY" \
    --show-fps \
    > "$LOG_FILE" 2>&1 &
  echo $! > "$PID_FILE"
  echo preview > "$MODE_FILE"
  wait_for_stream || true
  status_service
}

start_detect() {
  stop_service
  # 当前识别路径使用 ONNX CPU 模型；后续替换为 BPU 推理时，
  # 可以继续沿用同一个服务入口，减少现场操作变化。
  nohup python3 scripts/rdk/rdk_mipi_detect_preview.py \
    --host "$HOST" \
    --port "$PORT" \
    --model "$MODEL" \
    --classes "$CLASSES" \
    --pipe-id "$MIPI_PIPE_ID" \
    --video-index "$MIPI_VIDEO_INDEX" \
    --fps "$MIPI_FPS" \
    --channel "$MIPI_CHANNEL" \
    --sensor-width "$MIPI_SENSOR_WIDTH" \
    --sensor-height "$MIPI_SENSOR_HEIGHT" \
    --width "$MIPI_WIDTH" \
    --height "$MIPI_HEIGHT" \
    --conf "$CONF" \
    --detect-interval "$DETECT_INTERVAL" \
    --jpeg-quality "$JPEG_QUALITY" \
    > "$LOG_FILE" 2>&1 &
  echo $! > "$PID_FILE"
  echo detect > "$MODE_FILE"
  wait_for_stream || true
  status_service
}

status_service() {
  echo "project=$ROOT_DIR"
  echo "url=http://$(hostname -I | awk '{print $1}'):${PORT}/"
  echo "mode=$(cat "$MODE_FILE" 2>/dev/null || echo stopped)"
  echo "pid=$(cat "$PID_FILE" 2>/dev/null || true)"
  echo "log=$LOG_FILE"
  if is_running; then
    ps -p "$(cat "$PID_FILE")" -o pid,stat,etime,pcpu,pmem,cmd
  else
    echo "service=stopped"
  fi
  ss -ltnp 2>/dev/null | grep ":${PORT}" || true
}

case "$MODE" in
  preview)
    start_preview
    ;;
  detect|recognize|recognise)
    start_detect
    ;;
  stop)
    stop_service
    status_service
    ;;
  restart-preview)
    stop_service
    start_preview
    ;;
  restart-detect)
    stop_service
    start_detect
    ;;
  status)
    status_service
    ;;
  logs)
    tail -n "${LINES:-120}" "$LOG_FILE"
    ;;
  *)
    echo "Usage: $0 {preview|detect|stop|status|logs|restart-preview|restart-detect}" >&2
    exit 2
    ;;
esac
