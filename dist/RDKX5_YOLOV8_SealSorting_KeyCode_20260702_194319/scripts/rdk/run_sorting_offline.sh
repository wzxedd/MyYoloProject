#!/usr/bin/env bash
set -euo pipefail

# Offline foreground runner for RDK X5 seal sorting.
# This script is intended to be launched by systemd and must not daemonize.

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"

ENV_FILE="${ENV_FILE:-/etc/rdk_seal_sorting.env}"
if [[ -f "$ENV_FILE" ]]; then
  # shellcheck disable=SC1090
  source "$ENV_FILE"
fi

export HOST="${HOST:-0.0.0.0}"
export PORT="${PORT:-8090}"
export MODEL="${MODEL:-dist/rdkx5_deploy/config/mifengq_best_rdkx5.bin}"
export BACKEND="${BACKEND:-bpu}"
export CLASSES="${CLASSES:-dist/rdkx5_deploy/config/custom.list}"
export CALIBRATION="${CALIBRATION:-/userdata/rdk_seal_sorting/grasp_calibration.json}"

export MIPI_PIPE_ID="${MIPI_PIPE_ID:-1}"
export MIPI_CHANNEL="${MIPI_CHANNEL:-2}"
export MIPI_VIDEO_INDEX="${MIPI_VIDEO_INDEX:--1}"
export MIPI_SENSOR_WIDTH="${MIPI_SENSOR_WIDTH:-1920}"
export MIPI_SENSOR_HEIGHT="${MIPI_SENSOR_HEIGHT:-1080}"
export MIPI_WIDTH="${MIPI_WIDTH:-640}"
export MIPI_HEIGHT="${MIPI_HEIGHT:-480}"
export MIPI_FPS="${MIPI_FPS:--1}"

# Current converted .bin has low confidence on the live conveyor scene.
# Keep this configurable in /etc/rdk_seal_sorting.env.
export CONF="${CONF:-0.01}"
export IOU="${IOU:-0.45}"
export DETECT_INTERVAL="${DETECT_INTERVAL:-1}"
export MAX_TARGETS="${MAX_TARGETS:-1}"
export SORT_DEBOUNCE="${SORT_DEBOUNCE:-0.8}"

export TCP_HOST="${TCP_HOST:-127.0.0.1}"
export TCP_PORT="${TCP_PORT:-6000}"
export TCP_TIMEOUT="${TCP_TIMEOUT:-1.0}"
export SEND_INTERVAL="${SEND_INTERVAL:-0.5}"
export TCP_ENABLE="${TCP_ENABLE:-0}"

mkdir -p "$(dirname "$CALIBRATION")" /tmp/rdk_seal_sorting

if [[ ! -f "$MODEL" ]]; then
  echo "Model file not found: $MODEL" >&2
  exit 2
fi

if [[ ! -f "$CLASSES" ]]; then
  echo "Classes file not found: $CLASSES" >&2
  exit 2
fi

EXTRA_ARGS=()
if [[ "$TCP_ENABLE" == "1" || "$TCP_ENABLE" == "true" || "$TCP_ENABLE" == "TRUE" ]]; then
  EXTRA_ARGS+=(--tcp-enable)
fi

exec python3 scripts/rdk/vision_grasp_service.py \
  --host "$HOST" \
  --port "$PORT" \
  --model "$MODEL" \
  --backend "$BACKEND" \
  --classes "$CLASSES" \
  --calibration "$CALIBRATION" \
  --input-size 640 \
  --conf "$CONF" \
  --iou "$IOU" \
  --detect-interval "$DETECT_INTERVAL" \
  --max-targets "$MAX_TARGETS" \
  --sort-debounce "$SORT_DEBOUNCE" \
  --pipe-id "$MIPI_PIPE_ID" \
  --video-index "$MIPI_VIDEO_INDEX" \
  --fps "$MIPI_FPS" \
  --channel "$MIPI_CHANNEL" \
  --sensor-width "$MIPI_SENSOR_WIDTH" \
  --sensor-height "$MIPI_SENSOR_HEIGHT" \
  --width "$MIPI_WIDTH" \
  --height "$MIPI_HEIGHT" \
  --tcp-host "$TCP_HOST" \
  --tcp-port "$TCP_PORT" \
  --tcp-timeout "$TCP_TIMEOUT" \
  --send-interval "$SEND_INTERVAL" \
  "${EXTRA_ARGS[@]}"
