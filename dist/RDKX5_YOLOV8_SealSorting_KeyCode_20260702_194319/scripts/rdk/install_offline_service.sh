#!/usr/bin/env bash
set -euo pipefail

# Install RDK X5 seal sorting as an offline boot service.
# Run on board:
#   cd /userdata/rdkstudio/projects/studio-default-project/MyYoloProject
#   sudo bash scripts/rdk/install_offline_service.sh

SERVICE_NAME="${SERVICE_NAME:-rdk-seal-sorting}"
ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
ENV_FILE="${ENV_FILE:-/etc/rdk_seal_sorting.env}"
RUN_SCRIPT="$ROOT_DIR/scripts/rdk/run_sorting_offline.sh"

if [[ "$(id -u)" != "0" ]]; then
  echo "Please run as root: sudo bash scripts/rdk/install_offline_service.sh" >&2
  exit 1
fi

chmod +x "$RUN_SCRIPT" "$ROOT_DIR/scripts/rdk/rdk_grasp_service.sh" "$ROOT_DIR/scripts/rdk/run_grasp_bpu_8090.sh" 2>/dev/null || true

if [[ ! -f "$ENV_FILE" ]]; then
  cat > "$ENV_FILE" <<EOF
# RDK X5 seal sorting offline configuration.
HOST=0.0.0.0
PORT=8090
MODEL=dist/rdkx5_deploy/config/mifengq_best_rdkx5.bin
BACKEND=bpu
CLASSES=dist/rdkx5_deploy/config/custom.list
CALIBRATION=/userdata/rdk_seal_sorting/grasp_calibration.json

MIPI_PIPE_ID=1
MIPI_CHANNEL=2
MIPI_VIDEO_INDEX=-1
MIPI_SENSOR_WIDTH=1920
MIPI_SENSOR_HEIGHT=1080
MIPI_WIDTH=640
MIPI_HEIGHT=480
MIPI_FPS=-1

CONF=0.01
IOU=0.45
DETECT_INTERVAL=1
MAX_TARGETS=1
SORT_DEBOUNCE=0.8

# Enable TCP when an external controller is ready.
TCP_ENABLE=0
TCP_HOST=127.0.0.1
TCP_PORT=6000
TCP_TIMEOUT=1.0
SEND_INTERVAL=0.5
EOF
fi

cat > "$SERVICE_FILE" <<EOF
[Unit]
Description=RDK X5 Seal Sorting Offline Service
After=network.target
Wants=network.target

[Service]
Type=simple
WorkingDirectory=$ROOT_DIR
EnvironmentFile=-$ENV_FILE
ExecStart=$RUN_SCRIPT
Restart=always
RestartSec=3
KillSignal=SIGINT
TimeoutStopSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable "$SERVICE_NAME.service"
systemctl restart "$SERVICE_NAME.service"

echo "Installed and started: $SERVICE_NAME.service"
echo "Config: $ENV_FILE"
echo "Web: http://$(hostname -I | awk '{print $1}'):8090/"
systemctl --no-pager --full status "$SERVICE_NAME.service" || true
