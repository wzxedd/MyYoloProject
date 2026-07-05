#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

MODEL="${MODEL:-mifengq_best_rdkx5.bin}"
MIPI_WIDTH="${MIPI_WIDTH:-640}"
MIPI_HEIGHT="${MIPI_HEIGHT:-480}"
MIPI_SENSOR_WIDTH="${MIPI_SENSOR_WIDTH:-1920}"
MIPI_SENSOR_HEIGHT="${MIPI_SENSOR_HEIGHT:-1080}"
MIPI_PIPE_ID="${MIPI_PIPE_ID:-1}"
MIPI_VIDEO_INDEX="${MIPI_VIDEO_INDEX:--1}"
MIPI_FPS="${MIPI_FPS:--1}"
MIPI_CHANNEL="${MIPI_CHANNEL:-2}"
CONF="${CONF:-0.35}"
TRIGGER_Y="${TRIGGER_Y:-0.75}"
ACTUATOR_HOST="${ACTUATOR_HOST:-127.0.0.1}"
ACTUATOR_PORT="${ACTUATOR_PORT:-6000}"
DISPLAY_FLAG="${DISPLAY_FLAG:---no-display}"
SIM_ACTUATOR="${SIM_ACTUATOR:---simulate-actuator}"
BRIDGE_FLAG="${BRIDGE_FLAG:---disable-bridge}"
MAX_FRAMES="${MAX_FRAMES:-0}"
SENSOR_BACKEND="${SENSOR_BACKEND:-disabled}"
SENSOR_PIN="${SENSOR_PIN:-}"
SENSOR_CHIP="${SENSOR_CHIP:-gpiochip0}"
SENSOR_FILE="${SENSOR_FILE:-}"
SENSOR_ACTIVE_LOW_FLAG="${SENSOR_ACTIVE_LOW_FLAG:-}"
SENSOR_DEBOUNCE="${SENSOR_DEBOUNCE:-0.03}"
SENSOR_HOLD_TIME="${SENSOR_HOLD_TIME:-0.4}"
REQUIRE_SENSOR_FLAG="${REQUIRE_SENSOR_FLAG:-}"
MOTOR_BACKEND="${MOTOR_BACKEND:-disabled}"
MOTOR_PIN="${MOTOR_PIN:-}"
MOTOR_CHIP="${MOTOR_CHIP:-gpiochip0}"
MOTOR_FILE="${MOTOR_FILE:-}"
MOTOR_ACTIVE_LOW_FLAG="${MOTOR_ACTIVE_LOW_FLAG:-}"
MOTOR_ON_COMMAND="${MOTOR_ON_COMMAND:-}"
MOTOR_OFF_COMMAND="${MOTOR_OFF_COMMAND:-}"
MOTOR_AUTO_START_FLAG="${MOTOR_AUTO_START_FLAG:-}"
KEEP_MOTOR_ON_EXIT_FLAG="${KEEP_MOTOR_ON_EXIT_FLAG:-}"

EXTRA_HW_ARGS=(
  --sensor-backend "$SENSOR_BACKEND"
  --sensor-chip "$SENSOR_CHIP"
  --sensor-debounce "$SENSOR_DEBOUNCE"
  --sensor-hold-time "$SENSOR_HOLD_TIME"
  --motor-backend "$MOTOR_BACKEND"
  --motor-chip "$MOTOR_CHIP"
)

if [[ -n "$SENSOR_PIN" ]]; then EXTRA_HW_ARGS+=(--sensor-pin "$SENSOR_PIN"); fi
if [[ -n "$SENSOR_FILE" ]]; then EXTRA_HW_ARGS+=(--sensor-file "$SENSOR_FILE"); fi
if [[ -n "$SENSOR_ACTIVE_LOW_FLAG" ]]; then EXTRA_HW_ARGS+=(--sensor-active-low); fi
if [[ -n "$REQUIRE_SENSOR_FLAG" ]]; then EXTRA_HW_ARGS+=(--require-sensor); fi
if [[ -n "$MOTOR_PIN" ]]; then EXTRA_HW_ARGS+=(--motor-pin "$MOTOR_PIN"); fi
if [[ -n "$MOTOR_FILE" ]]; then EXTRA_HW_ARGS+=(--motor-file "$MOTOR_FILE"); fi
if [[ -n "$MOTOR_ACTIVE_LOW_FLAG" ]]; then EXTRA_HW_ARGS+=(--motor-active-low); fi
if [[ -n "$MOTOR_ON_COMMAND" ]]; then EXTRA_HW_ARGS+=(--motor-on-command "$MOTOR_ON_COMMAND"); fi
if [[ -n "$MOTOR_OFF_COMMAND" ]]; then EXTRA_HW_ARGS+=(--motor-off-command "$MOTOR_OFF_COMMAND"); fi
if [[ -n "$MOTOR_AUTO_START_FLAG" ]]; then EXTRA_HW_ARGS+=(--motor-auto-start); fi
if [[ -n "$KEEP_MOTOR_ON_EXIT_FLAG" ]]; then EXTRA_HW_ARGS+=(--keep-motor-on-exit); fi

python3 main_control.py \
  --camera-backend rdk-mipi \
  --model "$MODEL" \
  --classes dataset/labels/classes.txt \
  --input-size 640 \
  --mipi-width "$MIPI_WIDTH" \
  --mipi-height "$MIPI_HEIGHT" \
  --mipi-sensor-width "$MIPI_SENSOR_WIDTH" \
  --mipi-sensor-height "$MIPI_SENSOR_HEIGHT" \
  --mipi-pipe-id "$MIPI_PIPE_ID" \
  --mipi-video-index "$MIPI_VIDEO_INDEX" \
  --mipi-fps "$MIPI_FPS" \
  --mipi-channel "$MIPI_CHANNEL" \
  --conf "$CONF" \
  --iou 0.45 \
  --trigger-y "$TRIGGER_Y" \
  --debounce 1.0 \
  --actuator-host "$ACTUATOR_HOST" \
  --actuator-port "$ACTUATOR_PORT" \
  --max-frames "$MAX_FRAMES" \
  "${EXTRA_HW_ARGS[@]}" \
  $BRIDGE_FLAG \
  $SIM_ACTUATOR \
  $DISPLAY_FLAG
