import time

import cv2
import numpy as np


class RdkMipiCamera:
    """RDK X5 native MIPI camera wrapper.

    Uses D-Robotics' hobot_vio/libsrcampy API. Frames are returned as BGR
    numpy arrays so the rest of the project can keep using OpenCV-style images.
    """

    def __init__(
        self,
        width=640,
        height=480,
        sensor_width=1920,
        sensor_height=1080,
        pipe_id=1,
        video_index=-1,
        fps=-1,
        channel=2,
        warmup=0.5,
    ):
        self.width = int(width)
        self.height = int(height)
        self.sensor_width = int(sensor_width)
        self.sensor_height = int(sensor_height)
        self.pipe_id = int(pipe_id)
        self.video_index = int(video_index)
        self.fps = int(fps)
        self.channel = int(channel)
        self._opened = False
        self._cam = None

        try:
            from hobot_vio import libsrcampy as srcampy
        except ImportError:
            from hobot_vio_rdkx5 import libsrcampy as srcampy

        self._srcampy = srcampy
        self._cam = srcampy.Camera()

        # pipe_id 用来选择物理 MIPI 摄像头链路。当前 RDK X5 接线中，
        # cam2 在 libsrcampy 里对应 pipe_id=1。
        ret = self._cam.open_cam(
            self.pipe_id,
            self.video_index,
            self.fps,
            [self.width],
            [self.height],
            self.sensor_height,
            self.sensor_width,
        )
        self._opened = ret == 0 or ret is None
        if warmup and self._opened:
            time.sleep(float(warmup))

    def is_opened(self):
        return bool(self._opened)

    def read(self):
        if not self._opened or self._cam is None:
            return False, None

        # channel 选择的是 VSE 输出图像通道，不是物理摄像头接口。
        # 对当前 cam2 来说，channel=2 会返回符合 640x480 的 NV12 图像；
        # channel=0 可能返回尺寸不匹配的大 buffer，浏览器端会表现为花屏。
        img = self._cam.get_img(self.channel, self.width, self.height)
        if img is None:
            return False, None

        arr = np.frombuffer(img, dtype=np.uint8)
        expected = self.width * self.height * 3 // 2
        if arr.size < expected:
            return False, None

        # libsrcampy 返回 NV12 格式：前半部分是 Y 分量，后半部分是交错 UV 分量。
        nv12 = arr[:expected].reshape((self.height * 3 // 2, self.width))
        frame = cv2.cvtColor(nv12, cv2.COLOR_YUV2BGR_NV12)
        return True, frame

    def release(self):
        if self._cam is not None:
            try:
                self._cam.close_cam()
            except Exception:
                pass
        self._opened = False
