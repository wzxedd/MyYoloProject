#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

python3 main_control.py \
  --simulate-detections \
  --simulate-actuator \
  --classes dataset/labels/classes.txt \
  --sensor-backend sim \
  --sensor-debounce 0 \
  --sensor-sim-period 100 \
  --sensor-sim-active-time 100 \
  --require-sensor \
  --sensor-hold-time 0.8 \
  --motor-backend sim \
  --motor-auto-start \
  --disable-bridge \
  --max-frames 300 \
  --no-display
