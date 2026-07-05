import time
import os
import cv2
import numpy as np
import onnxruntime as ort

from utils.onnx_utils import preprocess, postprocess

ROOT = os.path.dirname(__file__)
MODEL_PATH = os.path.join(ROOT, "yolov8n.onnx")

def main(camera_idx=0, input_size=640, conf_thres=0.25, iou_thres=0.45):
    model_path = MODEL_PATH
    if not os.path.exists(model_path):
        model_path = os.path.join(os.getcwd(), "yolov8n.onnx")
    if not os.path.exists(model_path):
        raise FileNotFoundError("yolov8n.onnx not found in project root or script directory")

    print("Loading model:", model_path)
    sess = ort.InferenceSession(model_path, providers=['CPUExecutionProvider'])

    cap = cv2.VideoCapture(camera_idx)
    if not cap.isOpened():
        print("Cannot open camera index", camera_idx)
        return

    prev_t = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        img, r, dw, dh = preprocess(frame, input_size)
        input_name = sess.get_inputs()[0].name
        outputs = sess.run(None, {input_name: img})
        dets = postprocess(outputs[0], frame.shape[:2], input_size, conf_thres, iou_thres)

        for x1, y1, x2, y2, score, cls in dets:
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0,255,0), 2)
            cv2.putText(frame, f"{cls}:{score:.2f}", (int(x1), int(y1)-6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0),2)

        cur_t = time.time()
        fps = 1.0 / (cur_t - prev_t) if prev_t else 0
        prev_t = cur_t
        cv2.putText(frame, f"FPS: {fps:.1f}", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,0,255),2)
        cv2.imshow("detect", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
