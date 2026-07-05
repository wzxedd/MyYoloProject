#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="${ROOT_DIR:-/home/root/hobot_ws}"
MODEL_FILE="${MODEL_FILE:-config/mifengq_best_rdkx5.bin}"
CONFIG_FILE="${CONFIG_FILE:-config/custom_workconfig.json}"
CAMERA_MODE="${CAMERA_MODE:-mipi}"
MIPI_VIDEO_DEVICE="${MIPI_VIDEO_DEVICE:-F37}"
USB_VIDEO_DEVICE="${USB_VIDEO_DEVICE:-/dev/video0}"
USB_IMAGE_WIDTH="${USB_IMAGE_WIDTH:-640}"
USB_IMAGE_HEIGHT="${USB_IMAGE_HEIGHT:-480}"
USB_PIXEL_FORMAT="${USB_PIXEL_FORMAT:-mjpeg}"
USB_FRAMERATE="${USB_FRAMERATE:-30}"
RUN_DIR="${RUN_DIR:-/tmp/rdk_mifengq_bin}"
CAMERA_PID_FILE="$RUN_DIR/camera.pid"
DNN_PID_FILE="$RUN_DIR/dnn.pid"
CAMERA_LOG_FILE="$RUN_DIR/camera.log"
DNN_LOG_FILE="$RUN_DIR/dnn.log"

mkdir -p "$RUN_DIR"

set +u
source /opt/tros/humble/setup.bash
set -u
cd "$ROOT_DIR"

stop_service() {
  if [[ -f "$CAMERA_PID_FILE" ]]; then
    kill "$(cat "$CAMERA_PID_FILE")" 2>/dev/null || true
  fi
  if [[ -f "$DNN_PID_FILE" ]]; then
    kill "$(cat "$DNN_PID_FILE")" 2>/dev/null || true
  fi
  pkill -f 'mipi_cam_640x480_nv12_hbmem.launch.py' 2>/dev/null || true
  pkill -f 'hobot_usb_cam.launch.py' 2>/dev/null || true
  pkill -f 'dnn_node_example example' 2>/dev/null || true
  rm -f "$CAMERA_PID_FILE" "$DNN_PID_FILE"
}

status_service() {
  echo "root_dir=$ROOT_DIR"
  echo "camera_mode=$CAMERA_MODE"
  echo "model_file=$MODEL_FILE"
  echo "config_file=$CONFIG_FILE"
  echo "camera_pid=$(cat "$CAMERA_PID_FILE" 2>/dev/null || true)"
  echo "dnn_pid=$(cat "$DNN_PID_FILE" 2>/dev/null || true)"
  echo "camera_log=$CAMERA_LOG_FILE"
  echo "dnn_log=$DNN_LOG_FILE"
}

start_service() {
  stop_service

  case "$CAMERA_MODE" in
    mipi)
      nohup ros2 launch mipi_cam mipi_cam_640x480_nv12_hbmem.launch.py \
        mipi_video_device:="$MIPI_VIDEO_DEVICE" \
        > "$CAMERA_LOG_FILE" 2>&1 &
      echo $! > "$CAMERA_PID_FILE"
      ;;
    usb)
      nohup ros2 launch hobot_usb_cam hobot_usb_cam.launch.py \
        usb_video_device:="$USB_VIDEO_DEVICE" \
        usb_image_width:="$USB_IMAGE_WIDTH" \
        usb_image_height:="$USB_IMAGE_HEIGHT" \
        usb_pixel_format:="$USB_PIXEL_FORMAT" \
        usb_framerate:="$USB_FRAMERATE" \
        usb_zero_copy:=True \
        > "$CAMERA_LOG_FILE" 2>&1 &
      echo $! > "$CAMERA_PID_FILE"
      ;;
    *)
      echo "Unsupported CAMERA_MODE=$CAMERA_MODE. Use mipi or usb." >&2
      exit 2
      ;;
  esac

  sleep 2

  nohup bash -c "cd '$ROOT_DIR' && ros2 run dnn_node_example example --ros-args -p feed_type:=1 -p is_shared_mem_sub:=1 -p config_file:='$CONFIG_FILE'" \
    > "$DNN_LOG_FILE" 2>&1 &
  echo $! > "$DNN_PID_FILE"

  sleep 3
  status_service
}

case "${1:-start}" in
  start)
    start_service
    ;;
  stop)
    stop_service
    status_service
    ;;
  status)
    status_service
    ;;
  logs)
    tail -n "${LINES:-120}" "$CAMERA_LOG_FILE" "$DNN_LOG_FILE"
    ;;
  restart)
    stop_service
    start_service
    ;;
  *)
    echo "Usage: $0 {start|stop|status|logs|restart}" >&2
    exit 2
    ;;
esac
