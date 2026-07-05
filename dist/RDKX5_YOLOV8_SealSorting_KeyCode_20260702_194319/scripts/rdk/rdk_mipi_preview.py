#!/usr/bin/env python3
import argparse
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from camera_rdk_mipi import RdkMipiCamera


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


def capture_loop(args, store, stop_event):
    # 采集线程和 HTTP 服务分离，避免浏览器访问变慢时阻塞摄像头取帧。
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

        last_log = time.time()
        frames = 0
        while not stop_event.is_set():
            ok, frame = cam.read()
            if not ok or frame is None:
                store.set_error("camera read failed")
                time.sleep(0.05)
                continue

            # 将最新画面编码为 JPEG，供浏览器通过 MJPEG 实时显示。
            frames += 1
            if args.flip == "h":
                frame = cv2.flip(frame, 1)
            elif args.flip == "v":
                frame = cv2.flip(frame, 0)
            elif args.flip == "hv":
                frame = cv2.flip(frame, -1)

            if args.show_fps:
                now = time.time()
                if now > last_log:
                    fps = frames / (now - last_log)
                    frames = 0
                    last_log = now
                    args.current_fps = fps
                cv2.putText(
                    frame,
                    "FPS %.1f" % getattr(args, "current_fps", 0.0),
                    (12, 28),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2,
                    cv2.LINE_AA,
                )

            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), args.jpeg_quality]
            encoded, buf = cv2.imencode(".jpg", frame, encode_param)
            if encoded:
                store.update(buf.tobytes())
    finally:
        cam.release()


def make_handler(store):
    class PreviewHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                body = (
                    "<!doctype html><html><head><meta charset='utf-8'>"
                    "<title>RDK X5 MIPI Preview</title>"
                    "<style>body{margin:0;background:#111;color:#eee;font-family:sans-serif;}"
                    "header{padding:10px 14px;background:#1d1d1d;}img{display:block;max-width:100vw;max-height:calc(100vh - 44px);margin:auto;}</style>"
                    "</head><body><header>RDK X5 MIPI Camera Preview</header>"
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

            # MJPEG 可以直接在普通浏览器中显示，不需要额外前端播放器，
            # 适合板端调试和现场快速查看画面。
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
                    if store.error and store.jpeg is None:
                        continue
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

    return PreviewHandler


def parse_args():
    parser = argparse.ArgumentParser(description="RDK X5 MIPI camera MJPEG preview server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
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
    parser.add_argument("--flip", choices=["none", "h", "v", "hv"], default="none")
    parser.add_argument("--show-fps", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    store = FrameStore()
    stop_event = threading.Event()
    worker = threading.Thread(target=capture_loop, args=(args, store, stop_event), daemon=True)
    worker.start()

    server = ThreadingHTTPServer((args.host, args.port), make_handler(store))
    print("Preview server listening on http://%s:%d" % (args.host, args.port), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        server.shutdown()


if __name__ == "__main__":
    main()
