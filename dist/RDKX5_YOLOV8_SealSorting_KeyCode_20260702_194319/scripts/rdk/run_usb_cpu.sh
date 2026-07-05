#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

MODEL="${MODEL:-yolov8n.onnx}"
CAMERA="${CAMERA:-0}"
CONF="${CONF:-0.35}"
TRIGGER_Y="${TRIGGER_Y:-0.75}"
ACTUATOR_HOST="${ACTUATOR_HOST:-127.0.0.1}"
ACTUATOR_PORT="${ACTUATOR_PORT:-6000}"
DISPLAY_FLAG="${DISPLAY_FLAG:---no-display}"
SIM_ACTUATOR="${SIM_ACTUATOR:---simulate-actuator}"
BRIDGE_FLAG="${BRIDGE_FLAG:---disable-bridge}"

python3 main_control.py \
  --model "$MODEL" \
  --camera "$CAMERA" \
  --classes dataset/labels/classes.txt \
  --conf "$CONF" \
  --iou 0.45 \
  --trigger-y "$TRIGGER_Y" \
  --debounce 1.0 \
  --actuator-host "$ACTUATOR_HOST" \
  --actuator-port "$ACTUATOR_PORT" \
  $BRIDGE_FLAG \
  $SIM_ACTUATOR \
  $DISPLAY_FLAG
