#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

echo "[install] project: $(pwd)"
echo "[install] python: $(python3 --version)"

sudo apt update
sudo apt install -y python3-pip python3-opencv v4l-utils

python3 -m pip install --upgrade pip
python3 -m pip install numpy onnxruntime

echo "[install] checking imports"
python3 check_deps.py || true

echo "[install] done"
