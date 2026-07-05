#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8090}"
MODEL="${MODEL:-dist/rdkx5_deploy/config/mifengq_best_rdkx5.bin}"
BACKEND="${BACKEND:-auto}"
CLASSES="${CLASSES:-dist/rdkx5_deploy/config/custom.list}"
CALIBRATION="${CALIBRATION:-/tmp/rdk_seal_sorting/grasp_calibration.json}"

# 继续使用当前已经验证正常的 RDK X5 MIPI cam2 参数。
MIPI_PIPE_ID="${MIPI_PIPE_ID:-1}"
MIPI_CHANNEL="${MIPI_CHANNEL:-2}"
MIPI_VIDEO_INDEX="${MIPI_VIDEO_INDEX:--1}"
MIPI_SENSOR_WIDTH="${MIPI_SENSOR_WIDTH:-1920}"
MIPI_SENSOR_HEIGHT="${MIPI_SENSOR_HEIGHT:-1080}"
MIPI_WIDTH="${MIPI_WIDTH:-640}"
MIPI_HEIGHT="${MIPI_HEIGHT:-480}"
MIPI_FPS="${MIPI_FPS:--1}"

CONF="${CONF:-0.25}"
DETECT_INTERVAL="${DETECT_INTERVAL:-5}"
MAX_TARGETS="${MAX_TARGETS:-1}"
TCP_HOST="${TCP_HOST:-127.0.0.1}"
TCP_PORT="${TCP_PORT:-6000}"
TCP_ENABLE_FLAG="${TCP_ENABLE_FLAG:-}"
REQUIRE_CALIBRATION_FLAG="${REQUIRE_CALIBRATION_FLAG:-}"
BPU_INPUT_COLOR="${BPU_INPUT_COLOR:-bgr}"
BPU_INPUT_SCALE="${BPU_INPUT_SCALE:-1/255}"
export BPU_INPUT_COLOR BPU_INPUT_SCALE

PHOTO_TRIGGER_ENABLE="${PHOTO_TRIGGER_ENABLE:-}"
PHOTO_TRIGGER_BACKEND="${PHOTO_TRIGGER_BACKEND:-disabled}"
PHOTO_TRIGGER_PIN="${PHOTO_TRIGGER_PIN:-}"
PHOTO_TRIGGER_CHIP="${PHOTO_TRIGGER_CHIP:-gpiochip0}"
PHOTO_TRIGGER_FILE="${PHOTO_TRIGGER_FILE:-}"
PHOTO_TRIGGER_ACTIVE_LOW="${PHOTO_TRIGGER_ACTIVE_LOW:-}"
PHOTO_TRIGGER_EDGE="${PHOTO_TRIGGER_EDGE:-rising}"
PHOTO_TRIGGER_DELAY="${PHOTO_TRIGGER_DELAY:-0.0}"
PHOTO_TRIGGER_DEBOUNCE="${PHOTO_TRIGGER_DEBOUNCE:-0.03}"
PHOTO_TRIGGER_COOLDOWN="${PHOTO_TRIGGER_COOLDOWN:-0.4}"
PHOTO_TRIGGER_RESULT_HOLD="${PHOTO_TRIGGER_RESULT_HOLD:-1.2}"
PHOTO_TRIGGER_SAVE_DIR="${PHOTO_TRIGGER_SAVE_DIR:-/userdata/rdk_seal_sorting/trigger_captures}"
PHOTO_TRIGGER_SIM_PERIOD="${PHOTO_TRIGGER_SIM_PERIOD:-2.0}"
PHOTO_TRIGGER_SIM_ACTIVE_TIME="${PHOTO_TRIGGER_SIM_ACTIVE_TIME:-0.15}"

RUN_DIR="${RUN_DIR:-/tmp/rdk_seal_sorting}"
PID_FILE="$RUN_DIR/grasp_service.pid"
LOG_FILE="$RUN_DIR/grasp_service.log"
mkdir -p "$RUN_DIR"

stop_service() {
  if [[ -f "$PID_FILE" ]]; then
    oldpid="$(cat "$PID_FILE" 2>/dev/null || true)"
    if [[ -n "$oldpid" ]]; then
      kill "$oldpid" 2>/dev/null || true
      for _ in $(seq 1 20); do
        kill -0 "$oldpid" 2>/dev/null || break
        sleep 0.1
      done
      kill -9 "$oldpid" 2>/dev/null || true
    fi
  fi
  fuser -k "${PORT}/tcp" 2>/dev/null || true
  for _ in $(seq 1 30); do
    ss -ltn 2>/dev/null | grep -q ":${PORT} " || break
    sleep 0.1
  done
  rm -f "$PID_FILE"
}

if [[ "${1:-start}" == "stop" ]]; then
  stop_service
  exit 0
fi

if [[ "${1:-start}" == "status" ]]; then
  echo "url=http://$(hostname -I | awk '{print $1}'):${PORT}/"
  [[ -f "$PID_FILE" ]] && ps -p "$(cat "$PID_FILE")" -o pid,stat,etime,pcpu,pmem,cmd || true
  ss -ltnp 2>/dev/null | grep ":${PORT}" || true
  exit 0
fi

if [[ "${1:-start}" == "logs" ]]; then
  tail -n "${LINES:-120}" "$LOG_FILE"
  exit 0
fi

stop_service
EXTRA_ARGS=()
[[ -n "$TCP_ENABLE_FLAG" ]] && EXTRA_ARGS+=(--tcp-enable)
[[ -n "$REQUIRE_CALIBRATION_FLAG" ]] && EXTRA_ARGS+=(--require-calibration)
if [[ -n "$PHOTO_TRIGGER_ENABLE" ]]; then
  EXTRA_ARGS+=(--photo-trigger-enable)
  EXTRA_ARGS+=(--photo-trigger-backend "$PHOTO_TRIGGER_BACKEND")
  [[ -n "$PHOTO_TRIGGER_PIN" ]] && EXTRA_ARGS+=(--photo-trigger-pin "$PHOTO_TRIGGER_PIN")
  EXTRA_ARGS+=(--photo-trigger-chip "$PHOTO_TRIGGER_CHIP")
  [[ -n "$PHOTO_TRIGGER_FILE" ]] && EXTRA_ARGS+=(--photo-trigger-file "$PHOTO_TRIGGER_FILE")
  [[ -n "$PHOTO_TRIGGER_ACTIVE_LOW" ]] && EXTRA_ARGS+=(--photo-trigger-active-low)
  EXTRA_ARGS+=(--photo-trigger-edge "$PHOTO_TRIGGER_EDGE")
  EXTRA_ARGS+=(--photo-trigger-delay "$PHOTO_TRIGGER_DELAY")
  EXTRA_ARGS+=(--photo-trigger-debounce "$PHOTO_TRIGGER_DEBOUNCE")
  EXTRA_ARGS+=(--photo-trigger-cooldown "$PHOTO_TRIGGER_COOLDOWN")
  EXTRA_ARGS+=(--photo-trigger-result-hold "$PHOTO_TRIGGER_RESULT_HOLD")
  EXTRA_ARGS+=(--photo-trigger-save-dir "$PHOTO_TRIGGER_SAVE_DIR")
  EXTRA_ARGS+=(--photo-trigger-sim-period "$PHOTO_TRIGGER_SIM_PERIOD")
  EXTRA_ARGS+=(--photo-trigger-sim-active-time "$PHOTO_TRIGGER_SIM_ACTIVE_TIME")
fi

nohup python3 scripts/rdk/vision_grasp_service.py \
  --host "$HOST" \
  --port "$PORT" \
  --model "$MODEL" \
  --backend "$BACKEND" \
  --classes "$CLASSES" \
  --calibration "$CALIBRATION" \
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
  --max-targets "$MAX_TARGETS" \
  --tcp-host "$TCP_HOST" \
  --tcp-port "$TCP_PORT" \
  "${EXTRA_ARGS[@]}" \
  > "$LOG_FILE" 2>&1 &

echo $! > "$PID_FILE"
sleep 3
echo "url=http://$(hostname -I | awk '{print $1}'):${PORT}/"
ps -p "$(cat "$PID_FILE")" -o pid,stat,etime,pcpu,pmem,cmd || true
