import cv2


class Camera:
    """Unified camera wrapper.

    Supports either a GStreamer pipeline (useful for MIPI CSI on embedded boards)
    or a plain OpenCV device index / filename.
    """
    def __init__(self, source=0, gst_pipeline=None, width=640, height=480, fps=30):
        self.gst_pipeline = gst_pipeline
        self.source = source
        self.width = width
        self.height = height
        self.fps = fps

        if gst_pipeline:
            # Expect a full pipeline string
            self.cap = cv2.VideoCapture(gst_pipeline, cv2.CAP_GSTREAMER)
        else:
            try:
                src = int(source)
            except Exception:
                src = source
            self.cap = cv2.VideoCapture(src)

        # try to set properties (may be ignored on some backends)
        try:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, int(width))
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, int(height))
            self.cap.set(cv2.CAP_PROP_FPS, int(fps))
        except Exception:
            pass

    def is_opened(self):
        return self.cap.isOpened()

    def read(self):
        return self.cap.read()

    def release(self):
        try:
            self.cap.release()
        except Exception:
            pass


def build_v4l2_gst(device='/dev/video0', width=1280, height=720, fps=30):
    """Helper to build a simple v4l2 -> appsink pipeline usable with OpenCV.

    Example: pass the returned string to Camera(gst_pipeline=...)
    """
    return (
        f'v4l2src device={device} ! video/x-raw, width={width}, height={height}, '
        f'framerate={fps}/1 ! videoconvert ! appsink'
    )
