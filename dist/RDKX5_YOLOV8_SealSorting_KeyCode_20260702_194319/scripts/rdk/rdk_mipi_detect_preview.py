#!/usr/bin/env python3
import argparse
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import onnxruntime as ort

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from camera_rdk_mipi import RdkMipiCamera
from utils.onnx_utils import preprocess, postprocess


def load_classes(path):
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return [x.strip() for x in f.read().splitlines() if x.strip()]
    return []


class FrameStore:
    def __init__(self):
        self.cond = threading.Condition()
        self.jpeg = None
        self.frame_id = 0
        self.error = None

    def update(self, jpeg):
        with self.cond:
            self.jpeg = jpeg
            self.frame_id += 1
            self.error = None
            self.cond.notify_all()

    def set_error(self, error):
        with self.cond:
            self.error = error
            self.cond.notify_all()


def draw_detections(frame, dets, classes):
    for x1, y1, x2, y2, score, cls_id in dets:
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
        color = (0, 220, 80)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        if 0 <= cls_id < len(classes):
            name = classes[cls_id]
        else:
            name = "cls%d" % cls_id
        label = "%s %.2f" % (name, score)
        (tw, th), base = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
        top = max(0, y1 - th - base - 4)
        cv2.rectangle(frame, (x1, top), (x1 + tw + 6, top + th + base + 4), color, -1)
        cv2.putText(frame, label, (x1 + 3, top + th + 1), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 2)


def capture_detect_loop(args, store, stop_event):
    classes = load_classes(args.classes)
    # BPU 模型完成前，先用 ONNX CPU 推理保证实时识别流程可调试。
    sess = ort.InferenceSession(args.model, providers=["CPUExecutionProvider"])
    input_name = sess.get_inputs()[0].name
    cam = RdkMipiCamera(
        width=args.width,
        height=args.height,
        sensor_width=args.sensor_width,
        sensor_height=args.sensor_height,
        pipe_id=args.pipe_id,
        video_index=args.video_index,
        fps=args.fps,
        channel=args.channel,
        warmup=args.warmup,
    )
    try:
        if not cam.is_opened():
            store.set_error("camera open failed")
            return

        last_t = time.time()
        fps_smooth = 0.0
        frame_idx = 0
        last_dets = []
        last_infer_ms = 0.0

        while not stop_event.is_set():
            ok, frame = cam.read()
            if not ok or frame is None:
                store.set_error("camera read failed")
                time.sleep(0.05)
                continue

            frame_idx += 1
            # 每隔 N 帧做一次检测，降低 CPU 压力，同时保持摄像头预览流畅。
            run_detect = args.detect_interval <= 1 or frame_idx % args.detect_interval == 0
            if run_detect:
                infer_start = time.time()
                img, r, dw, dh = preprocess(frame, args.input_size)
                outputs = sess.run(None, {input_name: img})
                last_dets = postprocess(
                    outputs[0],
                    frame.shape[:2],
                    args.input_size,
                    args.conf,
                    args.iou,
                    r=r,
                    pad_w=dw,
                    pad_h=dh,
                )
                last_infer_ms = (time.time() - infer_start) * 1000.0

            draw_detections(frame, last_dets, classes)
            # 红色触发线表示后续分拣动作的判定区域。
            y_line = int(frame.shape[0] * args.trigger_y)
            cv2.line(frame, (0, y_line), (frame.shape[1], y_line), (0, 0, 255), 2)

            now = time.time()
            dt = max(now - last_t, 1e-6)
            last_t = now
            inst_fps = 1.0 / dt
            fps_smooth = inst_fps if fps_smooth <= 0 else fps_smooth * 0.85 + inst_fps * 0.15

            status = "FPS %.1f  infer %.0fms  dets %d" % (fps_smooth, last_infer_ms, len(last_dets))
            cv2.rectangle(frame, (0, 0), (frame.shape[1], 34), (0, 0, 0), -1)
            cv2.putText(frame, status, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)

            encoded, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), args.jpeg_quality])
            if encoded:
                store.update(buf.tobytes())
    finally:
        cam.release()


def make_handler(store):
    class DetectHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                body = (
                    "<!doctype html><html><head><meta charset='utf-8'>"
                    "<title>RDK X5 YOLO Preview</title>"
                    "<style>body{margin:0;background:#111;color:#eee;font-family:sans-serif;}"
                    "header{padding:10px 14px;background:#1d1d1d;}img{display:block;max-width:100vw;max-height:calc(100vh - 44px);margin:auto;}</style>"
                    "</head><body><header>RDK X5 YOLOv8 Realtime Detection</header>"
                    "<img src='/stream.mjpg'></body></html>"
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if self.path != "/stream.mjpg":
                self.send_error(404)
                return

            # 输出浏览器兼容的 MJPEG 流，每一段都是一张带检测框的 JPEG 图。
            self.send_response(200)
            self.send_header("Age", "0")
            self.send_header("Cache-Control", "no-cache, private")
            self.send_header("Pragma", "no-cache")
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.end_headers()
            last_id = -1
            while True:
                with store.cond:
                    store.cond.wait_for(lambda: store.frame_id != last_id or store.error, timeout=2.0)
                    jpeg = store.jpeg
                    last_id = store.frame_id
                if not jpeg:
                    continue
                try:
                    self.wfile.write(b"--frame\r\n")
                    self.wfile.write(b"Content-Type: image/jpeg\r\n")
                    self.wfile.write(("Content-Length: %d\r\n\r\n" % len(jpeg)).encode("ascii"))
                    self.wfile.write(jpeg)
                    self.wfile.write(b"\r\n")
                except (BrokenPipeError, ConnectionResetError):
                    break

    return DetectHandler


def parse_args():
    parser = argparse.ArgumentParser(description="RDK X5 MIPI YOLOv8 realtime detection preview")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--model", default="yolov8n.onnx")
    parser.add_argument("--classes", default="dataset/labels/classes.txt")
    parser.add_argument("--input-size", type=int, default=640)
    parser.add_argument("--conf", type=float, default=0.35)
    parser.add_argument("--iou", type=float, default=0.45)
    parser.add_argument("--trigger-y", type=float, default=0.75)
    parser.add_argument("--detect-interval", type=int, default=1)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--sensor-width", type=int, default=1920)
    parser.add_argument("--sensor-height", type=int, default=1080)
    # 默认参数为本项目在 RDK X5 上实测稳定的 MIPI cam2 配置。
    parser.add_argument("--pipe-id", type=int, default=1)
    parser.add_argument("--video-index", type=int, default=-1)
    parser.add_argument("--fps", type=int, default=-1)
    parser.add_argument("--channel", type=int, default=2)
    parser.add_argument("--warmup", type=float, default=1.0)
    parser.add_argument("--jpeg-quality", type=int, default=80)
    return parser.parse_args()


def main():
    args = parse_args()
    store = FrameStore()
    stop_event = threading.Event()
    worker = threading.Thread(target=capture_detect_loop, args=(args, store, stop_event), daemon=True)
    worker.start()

    server = ThreadingHTTPServer((args.host, args.port), make_handler(store))
    print("Detection preview listening on http://%s:%d" % (args.host, args.port), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        server.shutdown()


if __name__ == "__main__":
    main()
