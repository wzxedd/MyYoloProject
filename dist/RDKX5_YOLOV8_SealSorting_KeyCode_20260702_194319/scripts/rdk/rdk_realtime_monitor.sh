#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="${PROJECT_DIR:-/userdata/rdkstudio/projects/studio-default-project/MyYoloProject}"
PORT="${PORT:-8090}"
BACKEND="${BACKEND:-onnx}"
MAX_TARGETS="${MAX_TARGETS:-3}"
DETECT_INTERVAL="${DETECT_INTERVAL:-1}"
DESKTOP_DIR="${DESKTOP_DIR:-$HOME/Desktop}"
URL_FILE="$DESKTOP_DIR/rdk_sorting_stream_urls.txt"

mkdir -p "$DESKTOP_DIR"
cd "$PROJECT_DIR"

case "$BACKEND" in
  onnx)
    MODEL="${MODEL:-runs/seal_yolov8n_split/weights/best.onnx}"
    CONF="${CONF:-0.25}"
    ;;
  bpu|bin)
    BACKEND="bpu"
    MODEL="${MODEL:-dist/rdkx5_deploy/config/mifengq_best_rdkx5.bin}"
    CONF="${CONF:-0.01}"
    export BPU_INPUT_COLOR="${BPU_INPUT_COLOR:-bgr}"
    export BPU_INPUT_SCALE="${BPU_INPUT_SCALE:-1/255}"
    ;;
  *)
    echo "Unsupported BACKEND=$BACKEND, use onnx or bpu." >&2
    exit 2
    ;;
esac

CLASSES="${CLASSES:-dist/rdkx5_deploy/config/custom.list}"
ALL_IPS="$(hostname -I | xargs)"
IP="$(printf '%s\n' $ALL_IPS | awk '/^192\.168\.128\./ {print; exit}')"
if [[ -z "${IP:-}" ]]; then
  IP="$(printf '%s\n' $ALL_IPS | awk '{print; exit}')"
fi

stop_old_service() {
  if [[ -f /tmp/rdk_seal_sorting/grasp_service.pid ]]; then
    old_pid="$(cat /tmp/rdk_seal_sorting/grasp_service.pid 2>/dev/null || true)"
    if [[ -n "$old_pid" ]]; then
      kill "$old_pid" 2>/dev/null || true
    fi
  fi
  fuser -k "${PORT}/tcp" 2>/dev/null || true
  sleep "${CAMERA_RELEASE_WAIT:-8}"
}

write_urls() {
  {
  cat <<EOF
RDK X5 seal sorting realtime monitor

Backend: $BACKEND
Model:   $MODEL
Classes: $CLASSES
Port:    $PORT

Preferred address:
  Web UI:       http://$IP:$PORT/
  MJPEG stream: http://$IP:$PORT/stream.mjpg
  Raw snapshot: http://$IP:$PORT/snapshot_raw.jpg
  API status:   http://$IP:$PORT/api/status

All detected board addresses:
EOF
  for one_ip in $ALL_IPS; do
    cat <<EOF
  Web UI:       http://$one_ip:$PORT/
  MJPEG stream: http://$one_ip:$PORT/stream.mjpg
EOF
  done
  cat <<EOF

Switch examples:
  BACKEND=onnx /root/Desktop/rdk_realtime_monitor.sh
  BACKEND=bpu  /root/Desktop/rdk_realtime_monitor.sh
EOF
  } > "$URL_FILE"
}

start_service() {
  stop_old_service
  PORT="$PORT" \
  BACKEND="$BACKEND" \
  MODEL="$MODEL" \
  CLASSES="$CLASSES" \
  CONF="$CONF" \
  DETECT_INTERVAL="$DETECT_INTERVAL" \
  MAX_TARGETS="$MAX_TARGETS" \
  scripts/rdk/rdk_grasp_service.sh restart
}

print_status() {
  python3 - <<'PY'
import json
import time
import urllib.request

try:
    s = json.loads(urllib.request.urlopen("http://127.0.0.1:8090/api/status", timeout=3).read().decode())
    targets = s.get("targets", [])
    head = "[%s] running=%s fps=%s frame=%s targets=%d error=%s" % (
        time.strftime("%H:%M:%S"),
        s.get("running"),
        s.get("fps"),
        s.get("frame_id"),
        len(targets),
        s.get("error"),
    )
    print(head, flush=True)
    for i, t in enumerate(targets[:3], 1):
        sort = t.get("sort", {})
        print(
            "  #%d %-12s score=%.4f route=%s bbox=%s" % (
                i,
                t.get("class_name"),
                float(t.get("score", 0.0)),
                sort.get("route"),
                t.get("bbox"),
            ),
            flush=True,
        )
except Exception as exc:
    print("[%s] status read failed: %r" % (time.strftime("%H:%M:%S"), exc), flush=True)
PY
}

write_urls
echo "Starting RDK X5 realtime sorting monitor..."
echo "Backend: $BACKEND"
echo "Model:   $MODEL"
echo "URL file: $URL_FILE"
start_service

echo
echo "Realtime sorting video is being transmitted over HTTP:"
echo "  Web UI:       http://$IP:$PORT/"
echo "  MJPEG stream: http://$IP:$PORT/stream.mjpg"
echo "  API status:   http://$IP:$PORT/api/status"
echo
echo "Press Ctrl+C to stop this monitor window. The web service keeps running in background."
echo

while true; do
  print_status
  sleep "${MONITOR_INTERVAL:-2}"
done
