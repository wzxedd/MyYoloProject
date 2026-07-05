#!/usr/bin/env bash
set -euo pipefail

SERVICE_NAME="${SERVICE_NAME:-rdk-seal-sorting}"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

if [[ "$(id -u)" != "0" ]]; then
  echo "Please run as root: sudo bash scripts/rdk/uninstall_offline_service.sh" >&2
  exit 1
fi

systemctl stop "$SERVICE_NAME.service" 2>/dev/null || true
systemctl disable "$SERVICE_NAME.service" 2>/dev/null || true
rm -f "$SERVICE_FILE"
systemctl daemon-reload

echo "Uninstalled: $SERVICE_NAME.service"
echo "Configuration file is kept at /etc/rdk_seal_sorting.env"
