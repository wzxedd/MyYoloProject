#!/usr/bin/env python3
import argparse
import json
import math
import os
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import cv2
import numpy as np

try:
    import onnxruntime as ort
except Exception:
    ort = None

try:
    from hobot_dnn import pyeasy_dnn as hobot_dnn
except Exception:
    hobot_dnn = None

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from camera_rdk_mipi import RdkMipiCamera
from hardware_io import DigitalInput
from utils.onnx_utils import preprocess, postprocess


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def softmax(x, axis=-1):
    x = x - np.max(x, axis=axis, keepdims=True)
    ex = np.exp(x)
    return ex / np.sum(ex, axis=axis, keepdims=True)


DEFAULT_CALIBRATION = {
    "calibrated": False,
    "points": [],
    "angle_offset": 0.0,
    "target_height": 0.0,
    "valid_roi": {"xmin": 0, "ymin": 0, "xmax": 640, "ymax": 480},
}


SORT_RULES = {
    0: {"route": "A", "action": "black_seal", "name": "black_seal"},
    1: {"route": "NG", "action": "defect", "name": "defect"},
    2: {"route": "B", "action": "seal", "name": "seal"},
}


def load_classes(path):
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return [x.strip() for x in f.read().splitlines() if x.strip()]
    return []


def make_sort_decision(cls_id, class_name, score):
    rule = SORT_RULES.get(int(cls_id), {"route": "NG", "action": "unknown", "name": class_name or "未知"})
    return {
        "route": rule["route"],
        "action": rule["action"],
        "label": rule["name"],
        "class_id": int(cls_id),
        "class_name": class_name,
        "score": round(float(score), 4),
    }


class OnnxYoloSession:
    """ONNX CPU 推理后端，用于电脑调试或 BPU 不可用时回退。"""

    name = "onnx"

    def __init__(self, model_path):
        if ort is None:
            raise RuntimeError("onnxruntime 未安装，无法加载 ONNX 模型")
        self.sess = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        self.input_name = self.sess.get_inputs()[0].name

    def detect(self, frame, args):
        img, r, dw, dh = preprocess(frame, args.input_size)
        outputs = self.sess.run(None, {self.input_name: img})
        return postprocess(outputs[0], frame.shape[:2], args.input_size, args.conf, args.iou, r=r, pad_w=dw, pad_h=dh)


class BpuYoloSession:
    """RDK X5 BPU `.bin` 推理后端。

    模型由 OpenExplore 转换生成，常见 YOLOv8 输出为 3 个尺度的
    DFL 回归分支和分类分支，共 6 个输出。本类在板端通过 hobot_dnn
    加载 `.bin`，并在 Python 侧完成解码、NMS 和坐标还原。
    """

    name = "bpu"

    def __init__(self, model_path, class_count, reg_max=16, strides=None):
        if hobot_dnn is None:
            raise RuntimeError("未找到 hobot_dnn.pyeasy_dnn，无法加载 RDK X5 BPU .bin 模型")
        self.model_path = model_path
        self.class_count = int(class_count) if class_count else 1
        self.reg_max = int(reg_max)
        self.strides = strides or [8, 16, 32]
        models = hobot_dnn.load(model_path)
        if not models:
            raise RuntimeError("BPU 模型加载失败: %s" % model_path)
        self.model = models[0]
        in_prop = self.model.inputs[0].properties
        self.input_layout = str(getattr(in_prop, "layout", "NCHW")).upper()
        self.input_dtype = str(getattr(in_prop, "dtype", "float32")).lower()
        self.input_color = os.environ.get("BPU_INPUT_COLOR", "bgr").strip().lower()
        self.input_scale = os.environ.get("BPU_INPUT_SCALE", "1/255").strip().lower()
        self.debug = os.environ.get("BPU_DEBUG", "").lower() in ("1", "true", "yes", "on")
        self._debug_frames = 0

    def _forward(self, img):
        outputs = self.model.forward(img)
        arrays = []
        for out in outputs:
            buf = getattr(out, "buffer", out)
            arrays.append(np.asarray(buf))
        return arrays

    def _prepare_input(self, frame, input_size):
        # 按模型真实输入属性组织数据。当前 .bin 为 float32/NCHW，
        # 与 YOLOv8 ONNX 导出输入一致：RGB、归一化、CHW。
        h0, w0 = frame.shape[:2]
        r = input_size / max(h0, w0)
        new_unpad = (int(round(w0 * r)), int(round(h0 * r)))
        dw = (input_size - new_unpad[0]) / 2
        dh = (input_size - new_unpad[1]) / 2
        resized = cv2.resize(frame, new_unpad, interpolation=cv2.INTER_LINEAR)
        top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
        left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
        padded = cv2.copyMakeBorder(resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
        if self.input_color in ("rgb", "rbg"):
            padded = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB)
        if "float" in self.input_dtype:
            data = padded.astype(np.float32)
            if self.input_scale not in ("raw", "255", "none"):
                data = data / 255.0
        else:
            data = padded.astype(np.uint8)
        if self.input_layout == "NCHW":
            data = data.transpose(2, 0, 1)[None, ...]
        else:
            data = data[None, ...]
        return data, r, dw, dh

    def _to_hwc(self, arr):
        arr = np.asarray(arr)
        arr = np.squeeze(arr)
        if arr.ndim == 1:
            return None
        if arr.ndim == 2:
            return arr
        if arr.ndim != 3:
            return None
        # 输出可能是 CHW，也可能是 HWC。通道数一般为 class_count 或 4*reg_max。
        channel_candidates = [self.class_count, self.reg_max * 4]
        if arr.shape[0] in channel_candidates:
            return np.transpose(arr, (1, 2, 0))
        if arr.shape[-1] in channel_candidates:
            return arr
        if arr.shape[0] <= 256 and arr.shape[1] > 4 and arr.shape[2] > 4:
            return np.transpose(arr, (1, 2, 0))
        return arr

    def _split_outputs(self, outputs):
        pairs = {}
        for out in outputs:
            arr = self._to_hwc(out)
            if arr is None or arr.ndim != 3:
                continue
            h, w, c = arr.shape
            key = (h, w)
            item = pairs.setdefault(key, {})
            if c == self.class_count:
                item["cls"] = arr.astype(np.float32)
            elif c == self.reg_max * 4:
                item["reg"] = arr.astype(np.float32)
        return pairs

    def _decode_pair(self, reg, cls, stride):
        h, w, _ = reg.shape
        reg = reg.reshape(h, w, 4, self.reg_max)
        dist = (softmax(reg, axis=-1) * np.arange(self.reg_max, dtype=np.float32)).sum(axis=-1)
        scores = cls.astype(np.float32)
        if scores.size and (float(np.max(scores)) > 1.0 or float(np.min(scores)) < 0.0):
            scores = sigmoid(scores)

        yy, xx = np.meshgrid(np.arange(h, dtype=np.float32), np.arange(w, dtype=np.float32), indexing="ij")
        cx = (xx + 0.5) * stride
        cy = (yy + 0.5) * stride

        x1 = cx - dist[:, :, 0] * stride
        y1 = cy - dist[:, :, 1] * stride
        x2 = cx + dist[:, :, 2] * stride
        y2 = cy + dist[:, :, 3] * stride
        boxes = np.stack([x1, y1, x2, y2], axis=-1).reshape(-1, 4)
        scores = scores.reshape(-1, self.class_count)
        classes = np.argmax(scores, axis=1)
        conf = np.max(scores, axis=1)
        return boxes, conf, classes

    def detect(self, frame, args):
        inp, r, dw, dh = self._prepare_input(frame, args.input_size)
        outputs = self._forward(inp)
        if self.debug and self._debug_frames < 5:
            summary = []
            for i, out in enumerate(outputs):
                arr = np.asarray(out)
                try:
                    summary.append(
                        "%d:shape=%s dtype=%s min=%.5f max=%.5f"
                        % (i, tuple(arr.shape), arr.dtype, float(np.min(arr)), float(np.max(arr)))
                    )
                except ValueError:
                    summary.append("%d:shape=%s dtype=%s empty" % (i, tuple(arr.shape), arr.dtype))
            print("[BPU_DEBUG] outputs " + " | ".join(summary), flush=True)
        if len(outputs) == 1:
            # 部分 OpenExplore 转换配置会把 YOLOv8 后处理前输出合并成
            # (1, 4+class_num, 8400, 1)，等价于 ONNX 常见的 (1, C, N)。
            merged = np.squeeze(outputs[0], axis=-1) if np.asarray(outputs[0]).ndim == 4 and np.asarray(outputs[0]).shape[-1] == 1 else outputs[0]
            if self.debug and self._debug_frames < 5:
                pred = np.asarray(merged)
                if pred.ndim == 3:
                    pred2 = pred[0]
                else:
                    pred2 = pred
                if pred2.ndim == 2 and pred2.shape[0] < pred2.shape[1] and pred2.shape[0] <= 256:
                    cls_scores = pred2[4:, :]
                elif pred2.ndim == 2:
                    cls_scores = pred2[:, 4:]
                else:
                    cls_scores = np.asarray([])
                top = float(np.max(cls_scores)) if cls_scores.size else 0.0
                counts = [int(np.sum(cls_scores > t)) for t in (0.01, 0.03, 0.05, 0.10, 0.25)]
                print(
                    "[BPU_DEBUG] merged total=%d top=%.5f above[.01,.03,.05,.10,.25]=%s"
                    % (int(cls_scores.size), top, counts),
                    flush=True,
                )
                self._debug_frames += 1
            return postprocess(merged, frame.shape[:2], args.input_size, args.conf, args.iou, r=r, pad_w=dw, pad_h=dh)

        pairs = self._split_outputs(outputs)
        if not pairs:
            raise RuntimeError("BPU 输出形状无法识别，请检查 .bin 是否为 YOLOv8 6 输出模型")

        all_boxes, all_scores, all_classes = [], [], []
        for shape_key, stride in zip(sorted(pairs.keys(), reverse=True), self.strides):
            item = pairs[shape_key]
            if "reg" not in item or "cls" not in item:
                continue
            boxes, scores, classes = self._decode_pair(item["reg"], item["cls"], stride)
            all_boxes.append(boxes)
            all_scores.append(scores)
            all_classes.append(classes)
        if not all_boxes:
            return []

        boxes = np.concatenate(all_boxes, axis=0)
        scores = np.concatenate(all_scores, axis=0)
        classes = np.concatenate(all_classes, axis=0)
        if self.debug and self._debug_frames < 5:
            top = float(np.max(scores)) if scores.size else 0.0
            counts = [int(np.sum(scores > t)) for t in (0.01, 0.03, 0.05, 0.10, 0.25)]
            print(
                "[BPU_DEBUG] decoded total=%d top=%.5f above[.01,.03,.05,.10,.25]=%s"
                % (int(scores.size), top, counts),
                flush=True,
            )
            self._debug_frames += 1
        keep = scores > args.conf
        if not keep.any():
            return []
        boxes = boxes[keep]
        scores = scores[keep]
        classes = classes[keep]

        h0, w0 = frame.shape[:2]
        boxes[:, [0, 2]] = (boxes[:, [0, 2]] - dw) / r
        boxes[:, [1, 3]] = (boxes[:, [1, 3]] - dh) / r
        boxes[:, [0, 2]] = np.clip(boxes[:, [0, 2]], 0, w0 - 1)
        boxes[:, [1, 3]] = np.clip(boxes[:, [1, 3]], 0, h0 - 1)

        results = []
        for cls_id in np.unique(classes):
            idxs = np.where(classes == cls_id)[0]
            picked = postprocess_nms(boxes[idxs], scores[idxs], args.iou)
            for local_idx in picked:
                i = idxs[local_idx]
                x1, y1, x2, y2 = boxes[i]
                results.append((float(x1), float(y1), float(x2), float(y2), float(scores[i]), int(classes[i])))
        results.sort(key=lambda x: x[4], reverse=True)
        return results[:300]


def postprocess_nms(boxes, scores, iou_threshold):
    if len(boxes) == 0:
        return []
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    order = scores.argsort()[::-1]
    keep = []
    while order.size > 0:
        i = int(order[0])
        keep.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])
        inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
        denom = areas[i] + areas[order[1:]] - inter + 1e-9
        inds = np.where(inter / denom <= iou_threshold)[0]
        order = order[inds + 1]
    return keep


def build_detector(args, class_count):
    backend = args.backend
    if backend == "auto":
        backend = "bpu" if os.path.splitext(args.model)[1].lower() == ".bin" else "onnx"
    if backend == "bpu":
        return BpuYoloSession(args.model, class_count, reg_max=args.reg_max, strides=args.strides)
    if backend == "onnx":
        return OnnxYoloSession(args.model)
    raise RuntimeError("未知推理后端: %s" % args.backend)


def load_calibration(path):
    if not os.path.exists(path):
        return dict(DEFAULT_CALIBRATION)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    merged = dict(DEFAULT_CALIBRATION)
    merged.update(data)
    return merged


def save_calibration(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def compute_affine(points):
    """根据三点标定计算像素坐标到外部设备坐标的仿射矩阵。"""
    if len(points) != 3:
        return None
    src = []
    dst = []
    for p in points:
        src.append([float(p["px"]), float(p["py"]), 1.0])
        dst.append([float(p["x"]), float(p["y"])])
    src = np.asarray(src, dtype=np.float64)
    dst = np.asarray(dst, dtype=np.float64)
    try:
        matrix = np.linalg.solve(src, dst)
    except np.linalg.LinAlgError:
        return None
    return matrix


def pixel_to_world(matrix, px, py):
    if matrix is None:
        return None
    res = np.asarray([float(px), float(py), 1.0], dtype=np.float64).dot(matrix)
    return float(res[0]), float(res[1])


def locate_grasp_pose(frame, bbox):
    """在 YOLO 框内二次定位抓取点和角度。

    先在目标框内部做灰度分割和轮廓提取，再使用最小外接矩形得到
    更贴近真实物体的中心点和旋转角。若轮廓质量不足，则回退到
    YOLO 检测框中心，保证实时输出不中断。
    """
    x1, y1, x2, y2 = [int(round(v)) for v in bbox]
    h, w = frame.shape[:2]
    x1, x2 = max(0, x1), min(w - 1, x2)
    y1, y2 = max(0, y1), min(h - 1, y2)
    fallback = {
        "cx": (x1 + x2) / 2.0,
        "cy": (y1 + y2) / 2.0,
        "angle": 0.0,
        "source": "bbox",
        "area": 0.0,
        "quality": 0.0,
        "ring_center": {"x": (x1 + x2) / 2.0, "y": (y1 + y2) / 2.0},
        "ring_inner_radius": 0.0,
        "ring_outer_radius": 0.0,
    }
    if x2 <= x1 + 4 or y2 <= y1 + 4:
        return fallback

    crop = frame[y1:y2, x1:x2]
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    _, mask_a = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    mask_b = cv2.bitwise_not(mask_a)

    # 密封圈可能比背景深，也可能比背景亮，因此同时尝试正/反二值图。
    candidates = []
    hierarchy_candidates = []
    for mask in (mask_a, mask_b):
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)
        contours, hierarchy = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        candidates.extend(contours)
        if hierarchy is not None:
            hierarchy_candidates.append((contours, hierarchy[0]))

    if not candidates:
        return fallback

    contour = max(candidates, key=cv2.contourArea)
    area = float(cv2.contourArea(contour))
    box_area = float(max(1, (x2 - x1) * (y2 - y1)))
    quality = min(1.0, area / box_area)
    if area < 30:
        return fallback

    rect = cv2.minAreaRect(contour)
    (rcx, rcy), (rw, rh), angle = rect
    if rw <= 1 or rh <= 1:
        return fallback
    if angle < -45.0:
        angle += 90.0

    ring_cx = float(x1 + rcx)
    ring_cy = float(y1 + rcy)
    inner_radius = 0.0
    outer_radius = float(max(rw, rh) / 2.0)

    # 密封圈是环形件：如果二值图中存在“外轮廓包含内孔轮廓”，
    # 使用外轮廓和内孔轮廓中心的平均值作为密封圈中心，抗边缘缺口更稳。
    best_pair = None
    best_score = 0.0
    for contours, hierarchy in hierarchy_candidates:
        for idx, hinfo in enumerate(hierarchy):
            child = int(hinfo[2])
            if child < 0:
                continue
            outer = contours[idx]
            inner = contours[child]
            outer_area = float(cv2.contourArea(outer))
            inner_area = float(cv2.contourArea(inner))
            if outer_area < 30 or inner_area < 10 or inner_area >= outer_area:
                continue
            ratio = inner_area / outer_area
            if ratio < 0.05 or ratio > 0.85:
                continue
            score = outer_area * ratio
            if score > best_score:
                best_score = score
                best_pair = (outer, inner, outer_area, inner_area)

    if best_pair is not None:
        outer, inner, outer_area, inner_area = best_pair
        mo = cv2.moments(outer)
        mi = cv2.moments(inner)
        if abs(mo["m00"]) > 1e-6 and abs(mi["m00"]) > 1e-6:
            ocx = mo["m10"] / mo["m00"]
            ocy = mo["m01"] / mo["m00"]
            icx = mi["m10"] / mi["m00"]
            icy = mi["m01"] / mi["m00"]
            ring_cx = float(x1 + (ocx + icx) / 2.0)
            ring_cy = float(y1 + (ocy + icy) / 2.0)
            inner_radius = math.sqrt(inner_area / math.pi)
            outer_radius = math.sqrt(outer_area / math.pi)

    return {
        "cx": ring_cx,
        "cy": ring_cy,
        "angle": float(angle),
        "source": "ring" if best_pair is not None else "contour",
        "area": round(area, 2),
        "quality": round(quality, 4),
        "ring_center": {"x": ring_cx, "y": ring_cy},
        "ring_inner_radius": round(inner_radius, 2),
        "ring_outer_radius": round(outer_radius, 2),
    }


def estimate_target_angle(frame, bbox):
    """兼容旧逻辑：只返回估算角度。"""
    return locate_grasp_pose(frame, bbox)["angle"]


def refine_dark_object_bbox(frame, bbox, roi=None):
    """将 .bin 模型给出的粗框收紧到当前画面里的深色密封圈主体。

    该步骤不做抓取中心定位，只用于让识别框更贴合物体边界；类别和触发
    仍来自 BPU `.bin` 检测结果。
    """
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = [int(round(v)) for v in bbox]
    if roi:
        rx1 = int(float(roi.get("xmin", 0)))
        ry1 = int(float(roi.get("ymin", 0)))
        rx2 = int(float(roi.get("xmax", w - 1)))
        ry2 = int(float(roi.get("ymax", h - 1)))
    else:
        rx1, ry1, rx2, ry2 = 0, 0, w - 1, h - 1

    # 模型框较粗时，仅在有效区域内寻找深色主体，避免传送带暗背景拖大识别框。
    sx1 = max(0, rx1)
    sy1 = max(32, ry1)
    sx2 = min(w - 1, rx2)
    sy2 = min(h - 1, ry2)
    if sx2 <= sx1 + 20 or sy2 <= sy1 + 20:
        return bbox

    crop = frame[sy1:sy2, sx1:sx2]
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    # 黑色密封圈在绿色皮带上灰度较低，使用低灰度阈值找主体。
    mask = cv2.inRange(gray, 0, 95)
    kernel5 = np.ones((5, 5), np.uint8)
    kernel9 = np.ones((9, 9), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel5, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel9, iterations=2)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    best = None
    best_score = 0.0
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < 800:
            continue
        bx, by, bw, bh = cv2.boundingRect(contour)
        if bw < 50 or bh < 50:
            continue
        aspect = bw / max(1.0, float(bh))
        if aspect < 0.45 or aspect > 2.2:
            continue
        gx1, gy1 = sx1 + bx, sy1 + by
        gx2, gy2 = gx1 + bw, gy1 + bh
        cx, cy = (gx1 + gx2) / 2.0, (gy1 + gy2) / 2.0
        if roi and not in_roi(cx, cy, roi):
            continue
        # 优先选择面积大且接近原检测框中心的深色主体。
        dcx, dcy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        dist = math.hypot(cx - dcx, cy - dcy)
        score = area / (1.0 + dist * 0.02)
        if score > best_score:
            best_score = score
            best = (
                float(max(rx1, gx1)),
                float(max(ry1, gy1)),
                float(min(rx2, gx2)),
                float(min(ry2, gy2)),
            )

    return best if best is not None else bbox


def in_roi(cx, cy, roi):
    return (
        float(roi.get("xmin", 0)) <= cx <= float(roi.get("xmax", 1e9))
        and float(roi.get("ymin", 0)) <= cy <= float(roi.get("ymax", 1e9))
    )


class SharedState:
    def __init__(self, calibration_path):
        self.cond = threading.Condition()
        self.jpeg = None
        self.raw_jpeg = None
        self.frame_id = 0
        self.error = None
        self.running = False
        self.latest_targets = []
        self.latest_sent = []
        self.frame_size = [640, 480]
        self.started_at = time.time()
        self.last_frame_at = None
        self.fps = 0.0
        self.calibration_path = calibration_path
        self.calibration = load_calibration(calibration_path)
        self.affine = compute_affine(self.calibration.get("points", []))
        self.sort_total = 0
        self.sort_counts = {}
        self.sort_last_present = False
        self.sort_last_at = 0.0
        self.sort_last_decision = None
        self.trigger = {
            "enabled": False,
            "backend": "disabled",
            "active": False,
            "last_edge_at": None,
            "last_capture_at": None,
            "capture_count": 0,
            "last_image": None,
            "last_raw_image": None,
        }

    def update_frame(self, jpeg, targets, frame_size, raw_jpeg=None):
        with self.cond:
            now = time.time()
            if self.last_frame_at:
                instant_fps = 1.0 / max(1e-6, now - self.last_frame_at)
                self.fps = instant_fps if self.fps <= 0 else self.fps * 0.85 + instant_fps * 0.15
            self.last_frame_at = now
            self.jpeg = jpeg
            self.raw_jpeg = raw_jpeg
            self.latest_targets = targets
            self.frame_size = frame_size
            self.frame_id += 1
            self.error = None
            self.cond.notify_all()

    def update_trigger(self, **kwargs):
        with self.cond:
            self.trigger.update(kwargs)
            self.cond.notify_all()

    def update_sorting(self, targets, debounce=0.8):
        with self.cond:
            now = time.time()
            present = bool(targets)
            if present:
                decision = targets[0].get("sort", {})
                route = decision.get("route", "NG")
                self.sort_last_decision = decision
                if not self.sort_last_present and now - self.sort_last_at >= float(debounce):
                    self.sort_total += 1
                    self.sort_counts[route] = self.sort_counts.get(route, 0) + 1
                    self.sort_last_at = now
            self.sort_last_present = present

    def reset_sorting(self):
        with self.cond:
            self.sort_total = 0
            self.sort_counts = {}
            self.sort_last_present = False
            self.sort_last_at = 0.0
            self.sort_last_decision = None
            self.cond.notify_all()

    def set_error(self, msg):
        with self.cond:
            self.error = msg
            self.cond.notify_all()

    def set_calibration(self, data):
        with self.cond:
            merged = dict(DEFAULT_CALIBRATION)
            merged.update(data)
            self.affine = compute_affine(merged.get("points", []))
            merged["calibrated"] = self.affine is not None
            self.calibration = merged
            save_calibration(self.calibration_path, merged)

    def snapshot(self):
        with self.cond:
            now = time.time()
            return {
                "running": self.running,
                "error": self.error,
                "frame_id": self.frame_id,
                "frame_size": self.frame_size,
                "fps": round(self.fps, 2),
                "uptime": round(now - self.started_at, 2),
                "last_frame_age": None if self.last_frame_at is None else round(now - self.last_frame_at, 3),
                "calibration": self.calibration,
                "targets": self.latest_targets,
                "latest_sent": self.latest_sent,
                "trigger": dict(self.trigger),
                "sorting": {
                    "total": self.sort_total,
                    "counts": dict(self.sort_counts),
                    "last": self.sort_last_decision,
                },
            }


class TcpOutput:
    def __init__(self, host, port, timeout=1.0):
        self.host = host
        self.port = int(port)
        self.timeout = float(timeout)

    def send(self, payload):
        data = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
            sock.sendall(data)


def build_target(det, frame, classes, calibration, affine):
    x1, y1, x2, y2, score, cls_id = det
    # Simple sorting mode: use the BPU .bin model bbox and class directly.
    # 单纯识别模式：直接使用 YOLO 检测框中心，不做轮廓二次定位。
    cx = (float(x1) + float(x2)) / 2.0
    cy = (float(y1) + float(y2)) / 2.0
    angle = float(calibration.get("angle_offset", 0.0))
    world = pixel_to_world(affine, cx, cy)
    if world is None:
        wx, wy = None, None
    else:
        wx, wy = world
    name = classes[cls_id] if 0 <= cls_id < len(classes) else "cls%d" % cls_id
    sort = make_sort_decision(cls_id, name, score)
    return {
        "class_id": int(cls_id),
        "class_name": name,
        "score": round(float(score), 4),
        "sort": sort,
        "pixel": {"x": round(cx, 2), "y": round(cy, 2)},
        "grasp_pixel": {"x": round(cx, 2), "y": round(cy, 2)},
        "ring_center_pixel": {
            "x": round(cx, 2),
            "y": round(cy, 2),
        },
        "bbox": [round(float(v), 2) for v in (x1, y1, x2, y2)],
        "world": {
            "x": None if wx is None else round(wx, 3),
            "y": None if wy is None else round(wy, 3),
            "z": round(float(calibration.get("target_height", 0.0)), 3),
        },
        "grasp_world": {
            "x": None if wx is None else round(wx, 3),
            "y": None if wy is None else round(wy, 3),
            "z": round(float(calibration.get("target_height", 0.0)), 3),
        },
        "ring_center_world": {
            "x": None if wx is None else round(wx, 3),
            "y": None if wy is None else round(wy, 3),
            "z": round(float(calibration.get("target_height", 0.0)), 3),
        },
        "height": round(float(calibration.get("target_height", 0.0)), 3),
        "angle": round(angle, 3),
        "pose_source": "bbox",
        "pose_quality": 1.0,
        "contour_area": 0.0,
        "ring_inner_radius": 0.0,
        "ring_outer_radius": 0.0,
    }


def draw_targets(frame, targets, calibration):
    roi = calibration.get("valid_roi", {})
    x1 = int(float(roi.get("xmin", 0)))
    y1 = int(float(roi.get("ymin", 0)))
    x2 = int(float(roi.get("xmax", frame.shape[1] - 1)))
    y2 = int(float(roi.get("ymax", frame.shape[0] - 1)))
    cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 180, 0), 2)
    for t in targets:
        bx1, by1, bx2, by2 = [int(round(v)) for v in t["bbox"]]
        color = (0, 220, 80) if t["world"]["x"] is not None else (0, 180, 255)
        cv2.rectangle(frame, (bx1, by1), (bx2, by2), color, 2)
        label = "%s %.2f" % (t["class_name"][:18], t["score"])
        cv2.putText(frame, label, (bx1, max(20, by1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
        gx = int(t["grasp_pixel"]["x"])
        gy = int(t["grasp_pixel"]["y"])
        cv2.drawMarker(frame, (gx, gy), (0, 0, 255), markerType=cv2.MARKER_CROSS, markerSize=16, thickness=2)
        if t.get("pose_source") == "ring" and 1 < t.get("ring_outer_radius", 0) < 120:
            cv2.circle(frame, (gx, gy), int(t["ring_outer_radius"]), (255, 0, 255), 1)
        if t.get("pose_source") == "ring" and 1 < t.get("ring_inner_radius", 0) < 80:
            cv2.circle(frame, (gx, gy), int(t["ring_inner_radius"]), (255, 255, 0), 1)
        coord = "X%s Y%s Z%.1f A%.1f" % (t["world"]["x"], t["world"]["y"], t["height"], t["angle"])
        cv2.putText(frame, coord, (gx + 8, min(frame.shape[0] - 8, gy + 18)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)


class PhotoTriggerGate:
    """Photoelectric gate trigger for capture-on-object workflows."""

    def __init__(self, args, state):
        self.args = args
        self.state = state
        self.enabled = bool(args.photo_trigger_enable)
        self.last_active = False
        self.pending_at = None
        self.last_capture_at = 0.0
        self.capture_count = 0
        self.sensor = None
        if self.enabled:
            self.sensor = DigitalInput(
                backend=args.photo_trigger_backend,
                pin=args.photo_trigger_pin,
                chip=args.photo_trigger_chip,
                active_low=args.photo_trigger_active_low,
                debounce=args.photo_trigger_debounce,
                file_path=args.photo_trigger_file,
                sim_period=args.photo_trigger_sim_period,
                sim_active_time=args.photo_trigger_sim_active_time,
            )
        state.update_trigger(
            enabled=self.enabled,
            backend=args.photo_trigger_backend if self.enabled else "disabled",
            active=False,
            edge=args.photo_trigger_edge,
            delay=args.photo_trigger_delay,
            cooldown=args.photo_trigger_cooldown,
        )

    def close(self):
        if self.sensor is not None:
            self.sensor.close()

    def poll(self):
        if not self.enabled:
            return True, False

        now = time.time()
        active = bool(self.sensor.is_active())
        edge_hit = self._edge_hit(active)
        self.last_active = active

        if edge_hit and now - self.last_capture_at >= float(self.args.photo_trigger_cooldown):
            self.pending_at = now + max(0.0, float(self.args.photo_trigger_delay))
            self.state.update_trigger(active=active, last_edge_at=now, pending=True)

        should_capture = False
        if self.pending_at is not None and now >= self.pending_at:
            self.pending_at = None
            self.last_capture_at = now
            self.capture_count += 1
            should_capture = True

        self.state.update_trigger(
            active=active,
            pending=self.pending_at is not None,
            capture_count=self.capture_count,
        )
        return should_capture, active

    def _edge_hit(self, active):
        edge = self.args.photo_trigger_edge
        if edge == "rising":
            return active and not self.last_active
        if edge == "falling":
            return (not active) and self.last_active
        if edge == "both":
            return active != self.last_active
        if edge == "level":
            return active
        return False


def save_trigger_capture(args, raw_frame, annotated_frame, capture_count):
    if not args.photo_trigger_save_dir:
        return None, None
    os.makedirs(args.photo_trigger_save_dir, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    ms = int((time.time() % 1) * 1000)
    base = "trigger_%s_%03d_%04d" % (ts, ms, int(capture_count))
    raw_path = os.path.join(args.photo_trigger_save_dir, base + "_raw.jpg")
    ann_path = os.path.join(args.photo_trigger_save_dir, base + "_det.jpg")
    cv2.imwrite(raw_path, raw_frame, [int(cv2.IMWRITE_JPEG_QUALITY), args.jpeg_quality])
    cv2.imwrite(ann_path, annotated_frame, [int(cv2.IMWRITE_JPEG_QUALITY), args.jpeg_quality])
    return raw_path, ann_path


def vision_loop(args, state, stop_event):
    classes = load_classes(args.classes)
    detector = build_detector(args, len(classes) or args.class_num)
    print("Detection backend: %s, model: %s" % (detector.name, args.model), flush=True)
    tcp = TcpOutput(args.tcp_host, args.tcp_port, args.tcp_timeout)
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
    trigger_gate = PhotoTriggerGate(args, state)
    last_sent_at = 0.0
    last_dets = []
    last_trigger_targets = []
    last_trigger_until = 0.0
    frame_idx = 0
    state.running = True
    try:
        if not cam.is_opened():
            state.set_error("MIPI 摄像头打开失败")
            return
        while not stop_event.is_set():
            ok, frame = cam.read()
            if not ok or frame is None:
                state.set_error("MIPI 摄像头取帧失败")
                time.sleep(0.05)
                continue

            frame_idx += 1
            trigger_capture, sensor_active = trigger_gate.poll()
            if args.photo_trigger_enable:
                should_detect = trigger_capture
            else:
                should_detect = args.detect_interval <= 1 or frame_idx % args.detect_interval == 0
            if should_detect:
                last_dets = detector.detect(frame, args)
            elif args.photo_trigger_enable:
                last_dets = []

            with state.cond:
                calibration = dict(state.calibration)
                affine = None if state.affine is None else state.affine.copy()

            roi = calibration.get("valid_roi", {})
            targets = []
            for det in last_dets:
                x1, y1, x2, y2, score, cls_id = det
                cx = (x1 + x2) / 2.0
                cy = (y1 + y2) / 2.0
                if not in_roi(cx, cy, roi):
                    continue
                target = build_target(det, frame, classes, calibration, affine)
                if target["world"]["x"] is None and args.require_calibration:
                    continue
                targets.append(target)

            targets.sort(key=lambda x: x["score"], reverse=True)
            selected = targets[: max(1, args.max_targets)]
            if args.photo_trigger_enable and not trigger_capture:
                selected = last_trigger_targets if time.time() <= last_trigger_until else []
            elif args.photo_trigger_enable and trigger_capture:
                last_trigger_targets = selected
                last_trigger_until = time.time() + max(0.0, float(args.photo_trigger_result_hold))

            if (not args.photo_trigger_enable) or trigger_capture:
                state.update_sorting(selected, debounce=args.sort_debounce)
            now = time.time()
            if args.tcp_enable and selected and ((not args.photo_trigger_enable) or trigger_capture) and now - last_sent_at >= args.send_interval:
                payload = {
                    "type": "seal_sorting_result",
                    "timestamp": now,
                    "count": len(selected),
                    "sort": selected[0].get("sort", {}),
                    "targets": selected,
                    "trigger": dict(state.trigger),
                }
                try:
                    tcp.send(payload)
                    last_sent_at = now
                    with state.cond:
                        state.latest_sent = selected
                except Exception as exc:
                    state.set_error("TCP 输出失败: %s" % exc)

            raw_frame = frame.copy()
            raw_encoded, raw_buf = cv2.imencode(".jpg", raw_frame, [int(cv2.IMWRITE_JPEG_QUALITY), args.jpeg_quality])
            raw_jpeg = raw_buf.tobytes() if raw_encoded else None

            draw_targets(frame, selected, calibration)
            status = "targets %d/%d  calibrated %s" % (len(selected), len(targets), bool(calibration.get("calibrated")))
            if args.photo_trigger_enable:
                status = "photo gate %s  %s" % ("ON" if sensor_active else "OFF", status)
            cv2.rectangle(frame, (0, 0), (frame.shape[1], 32), (0, 0, 0), -1)
            cv2.putText(frame, status, (10, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)

            if args.photo_trigger_enable and trigger_capture:
                raw_path, ann_path = save_trigger_capture(args, raw_frame, frame, trigger_gate.capture_count)
                state.update_trigger(
                    last_capture_at=time.time(),
                    last_raw_image=raw_path,
                    last_image=ann_path,
                    capture_count=trigger_gate.capture_count,
                )
                print(
                    "Photo trigger capture #%d active=%s targets=%d raw=%s det=%s"
                    % (trigger_gate.capture_count, sensor_active, len(selected), raw_path, ann_path),
                    flush=True,
                )

            encoded, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), args.jpeg_quality])
            if encoded:
                state.update_frame(buf.tobytes(), selected, [frame.shape[1], frame.shape[0]], raw_jpeg=raw_jpeg)
    finally:
        state.running = False
        trigger_gate.close()
        cam.release()


INDEX_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>密封圈分拣系统</title>
  <style>
    body{margin:0;background:#f2f4f7;color:#17202a;font-family:Arial,"Microsoft YaHei",sans-serif;}
    header{height:44px;background:#17202a;color:#fff;display:flex;align-items:center;padding:0 16px;font-weight:700;}
    main{display:grid;grid-template-columns:minmax(660px,1fr) 360px;gap:14px;padding:14px;}
    .stage{position:relative;background:#111;width:640px;height:480px;max-width:100%;margin:auto;border:1px solid #222;}
    .stage img{width:640px;height:480px;display:block;}
    .stage canvas{position:absolute;inset:0;width:640px;height:480px;cursor:default;}
    .panel{background:#fff;border:1px solid #d9dee7;border-radius:6px;padding:12px;}
    h3{margin:0 0 10px;font-size:16px;}
    label{display:block;font-size:13px;margin:8px 0 4px;color:#3d4a5c;}
    input,select{width:100%;box-sizing:border-box;padding:7px;border:1px solid #cbd3df;border-radius:4px;}
    button{padding:8px 10px;border:0;border-radius:4px;background:#136f63;color:#fff;cursor:pointer;margin:4px 4px 4px 0;}
    button.secondary{background:#46566b;}
    button.danger{background:#a33b3b;}
    .row{display:grid;grid-template-columns:1fr 1fr;gap:8px;}
    .small{font-size:12px;color:#5f6b7a;line-height:1.45;}
    .summary{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;margin:8px 0;}
    .summary div{background:#f5f7fa;border:1px solid #d9dee7;border-radius:4px;padding:6px;font-size:12px;}
    .summary b{display:block;font-size:16px;color:#17202a;margin-top:2px;}
    .target-list{font-size:12px;border:1px solid #d9dee7;border-radius:4px;overflow:hidden;margin:8px 0;}
    .target-list table{width:100%;border-collapse:collapse;}
    .target-list th,.target-list td{padding:5px;border-bottom:1px solid #edf0f5;text-align:left;}
    .target-list th{background:#f5f7fa;color:#3d4a5c;}
    pre{background:#111;color:#e7f6ef;padding:8px;border-radius:4px;height:150px;overflow:auto;font-size:12px;}
    .point{border-top:1px solid #edf0f5;padding-top:8px;margin-top:8px;}
  </style>
</head>
<body>
<header>密封圈分拣系统</header>
<main>
  <section class="panel">
    <div class="stage">
      <img id="stream" src="/stream.mjpg">
      <canvas id="overlay" width="640" height="480"></canvas>
    </div>
    <p class="small">画面叠加 X/Y 网格与 Z 高度；蓝框为有效抓取区域，绿点为当前三点标定像素位置。</p>
  </section>
  <aside class="panel">
    <h3>三点标定</h3>
    <p class="small">依次输入 3 个标定点的像素坐标与对应外部坐标：点1为原点，点2定义 X 方向，点3定义 Y 方向。保存后会自动回填到页面，并在状态栏显示是否已标定。</p>
    <div id="points"></div>
    <div class="row">
      <div><label>角度补偿(度)</label><input id="angleOffset" type="number" value="0" step="0.1"></div>
      <div><label>目标高度Z</label><input id="targetHeight" type="number" value="0" step="0.1"></div>
    </div>
    <h3>有效区域</h3>
    <div class="row"><div><label>X最小</label><input id="xmin" type="number" value="0"></div><div><label>X最大</label><input id="xmax" type="number" value="640"></div></div>
    <div class="row"><div><label>Y最小</label><input id="ymin" type="number" value="0"></div><div><label>Y最大</label><input id="ymax" type="number" value="480"></div></div>
    <button onclick="saveCalibration()">保存标定</button>
    <button class="secondary" onclick="loadStatus()">刷新状态</button>
    <button class="danger" onclick="sendLatest()">手动发送目标</button>
    <button class="secondary" onclick="resetSorting()">清零计数</button>
    <h3>状态</h3>
    <div class="summary">
      <div>运行状态<b id="runState">--</b></div>
      <div>标定状态<b id="calState">--</b></div>
      <div>目标数量<b id="targetCount">0</b></div>
      <div>分拣总数<b id="sortTotal">0</b></div>
      <div>A通道<b id="sortA">0</b></div>
      <div>B通道<b id="sortB">0</b></div>
      <div>C通道<b id="sortC">0</b></div>
      <div>当前分拣<b id="sortLast">--</b></div>
      <div>帧序号<b id="frameId">0</b></div>
      <div>实时帧率<b id="fpsValue">0</b></div>
      <div>异常信息<b id="errorText">无</b></div>
    </div>
    <div class="target-list">
      <table>
        <thead><tr><th>目标</th><th>通道</th><th>X</th><th>Y</th><th>Z</th><th>角度</th></tr></thead>
        <tbody id="targetRows"><tr><td colspan="6">暂无目标</td></tr></tbody>
      </table>
    </div>
    <pre id="status">等待状态...</pre>
  </aside>
</main>
<script>
const pts = [
  {px:0,py:0,x:0,y:0,z:0},
  {px:0,py:0,x:100,y:0,z:0},
  {px:0,py:0,x:0,y:100,z:0},
];
let latestStatus = null;
function renderInputs(){
  const root=document.getElementById('points');
  root.innerHTML='';
  pts.forEach((p,i)=>{
    root.insertAdjacentHTML('beforeend', `<div class="point"><b>点${i+1}</b>
      <div class="row"><div><label>像素X</label><input id="px${i}" type="number" value="${p.px}" step="0.1"></div><div><label>像素Y</label><input id="py${i}" type="number" value="${p.py}" step="0.1"></div></div>
      <div class="row"><div><label>外部X</label><input id="x${i}" type="number" value="${p.x}" step="0.1"></div><div><label>外部Y</label><input id="y${i}" type="number" value="${p.y}" step="0.1"></div></div>
    </div>`);
  });
}
function setInputValue(id,value){
  const el=document.getElementById(id);
  if(el&&value!==undefined&&value!==null) el.value=value;
}
function applyCalibrationToForm(calibration){
  if(!calibration) return;
  const points=calibration.points||[];
  for(let i=0;i<3;i++){
    const p=points[i]||pts[i]||{};
    setInputValue('px'+i,p.px||0);
    setInputValue('py'+i,p.py||0);
    setInputValue('x'+i,p.x||0);
    setInputValue('y'+i,p.y||0);
  }
  const roi=calibration.valid_roi||{};
  setInputValue('angleOffset',calibration.angle_offset||0);
  setInputValue('targetHeight',calibration.target_height||0);
  setInputValue('xmin',roi.xmin||0);
  setInputValue('ymin',roi.ymin||0);
  setInputValue('xmax',roi.xmax||640);
  setInputValue('ymax',roi.ymax||480);
  drawOverlay();
}
function readCalibration(){
  const points=[];
  for(let i=0;i<3;i++){
    points.push({
      px:parseFloat(document.getElementById('px'+i).value),
      py:parseFloat(document.getElementById('py'+i).value),
      x:parseFloat(document.getElementById('x'+i).value),
      y:parseFloat(document.getElementById('y'+i).value)
    });
  }
  return {
    points,
    angle_offset:parseFloat(document.getElementById('angleOffset').value),
    target_height:parseFloat(document.getElementById('targetHeight').value),
    valid_roi:{
      xmin:parseFloat(document.getElementById('xmin').value),
      ymin:parseFloat(document.getElementById('ymin').value),
      xmax:parseFloat(document.getElementById('xmax').value),
      ymax:parseFloat(document.getElementById('ymax').value)
    }
  };
}
async function saveCalibration(){
  const res=await fetch('/api/calibration',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(readCalibration())});
  const data=await res.json();
  document.getElementById('status').textContent=JSON.stringify(data,null,2);
  if(data.calibration) applyCalibrationToForm(data.calibration);
  updateSummary(data);
  drawOverlay();
}
async function loadStatus(){
  const res=await fetch('/api/status');
  const data=await res.json();
  latestStatus=data;
  updateSummary(data);
  document.getElementById('status').textContent=JSON.stringify(data,null,2);
  drawOverlay();
}
async function loadInitialCalibration(){
  const res=await fetch('/api/calibration');
  applyCalibrationToForm(await res.json());
}
async function sendLatest(){
  const res=await fetch('/api/send_latest',{method:'POST'});
  document.getElementById('status').textContent=JSON.stringify(await res.json(),null,2);
}
async function resetSorting(){
  const res=await fetch('/api/reset_sorting',{method:'POST'});
  const data=await res.json();
  document.getElementById('status').textContent=JSON.stringify(data,null,2);
  loadStatus();
}
function updateSummary(data){
  document.getElementById('runState').textContent=data.running?'运行中':'未运行';
  document.getElementById('calState').textContent=(data.calibration&&data.calibration.calibrated)?'已标定':'未标定';
  document.getElementById('targetCount').textContent=(data.targets||[]).length;
  const sorting=data.sorting||{};
  const counts=sorting.counts||{};
  const last=sorting.last||{};
  document.getElementById('sortTotal').textContent=sorting.total||0;
  document.getElementById('sortA').textContent=counts.A||0;
  document.getElementById('sortB').textContent=counts.B||0;
  document.getElementById('sortC').textContent=counts.C||0;
  document.getElementById('sortLast').textContent=last.route?`${last.route} ${last.label||last.class_name||''}`:'--';
  document.getElementById('frameId').textContent=data.frame_id||0;
  document.getElementById('fpsValue').textContent=Number(data.fps||0).toFixed(1);
  document.getElementById('errorText').textContent=data.error||'无';
  const rows=document.getElementById('targetRows');
  const targets=data.targets||[];
  if(!targets.length){
    rows.innerHTML='<tr><td colspan="6">暂无目标</td></tr>';
    return;
  }
  rows.innerHTML=targets.map((t,idx)=>{
    const w=t.grasp_world||t.world||{};
    const p=t.grasp_pixel||t.pixel||{};
    const sort=t.sort||{};
    const x=(w.x!==null&&w.x!==undefined)?Number(w.x).toFixed(2):Number(p.x||0).toFixed(1);
    const y=(w.y!==null&&w.y!==undefined)?Number(w.y).toFixed(2):Number(p.y||0).toFixed(1);
    const z=Number((w.z!==undefined&&w.z!==null)?w.z:(t.height||0)).toFixed(2);
    return `<tr><td>${t.class_name||idx+1}</td><td>${sort.route||'--'}</td><td>${x}</td><td>${y}</td><td>${z}</td><td>${Number(t.angle||0).toFixed(1)}</td></tr>`;
  }).join('');
}
function drawOverlay(){
  const c=document.getElementById('overlay'),ctx=c.getContext('2d');
  ctx.clearRect(0,0,c.width,c.height);
  const calibration=readCalibration();
  const r=calibration.valid_roi;
  drawCoordinateGrid(ctx,c.width,c.height,calibration);
  ctx.strokeStyle='#1e88e5';ctx.lineWidth=2;ctx.strokeRect(r.xmin,r.ymin,r.xmax-r.xmin,r.ymax-r.ymin);
  ctx.fillStyle='#00c853';
  for(let i=0;i<3;i++){
    const px=parseFloat(document.getElementById('px'+i).value),py=parseFloat(document.getElementById('py'+i).value);
    ctx.beginPath();ctx.arc(px,py,5,0,Math.PI*2);ctx.fill();ctx.fillText('P'+(i+1),px+7,py-7);
  }
  drawTargetCoordinates(ctx);
}
function drawCoordinateGrid(ctx,w,h,calibration){
  const step=80;
  ctx.save();
  ctx.font='11px Arial';
  ctx.textBaseline='top';
  ctx.lineWidth=1;
  for(let x=0;x<=w;x+=step){
    ctx.strokeStyle=x===0?'rgba(255,80,80,0.85)':'rgba(255,255,255,0.26)';
    ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke();
    ctx.fillStyle='rgba(255,255,255,0.86)';
    ctx.fillText('X '+x,Math.min(x+3,w-38),4);
  }
  for(let y=0;y<=h;y+=step){
    ctx.strokeStyle=y===0?'rgba(80,255,120,0.85)':'rgba(255,255,255,0.26)';
    ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();
    ctx.fillStyle='rgba(255,255,255,0.86)';
    ctx.fillText('Y '+y,4,Math.min(y+3,h-14));
  }
  ctx.fillStyle='rgba(0,0,0,0.56)';
  ctx.fillRect(8,h-32,150,22);
  ctx.fillStyle='#fff';
  ctx.fillText('Z '+Number(calibration.target_height||0).toFixed(1),16,h-27);
  ctx.restore();
}
function drawTargetCoordinates(ctx){
  const targets=(latestStatus&&latestStatus.targets)||[];
  ctx.save();
  ctx.font='12px Arial';
  ctx.textBaseline='top';
  targets.forEach((t,idx)=>{
    const p=t.grasp_pixel||t.pixel||{};
    const wx=t.grasp_world||t.world||{};
    const x=Number(p.x), y=Number(p.y);
    if(!Number.isFinite(x)||!Number.isFinite(y)) return;
    const hasWorld=wx.x!==null&&wx.x!==undefined&&wx.y!==null&&wx.y!==undefined;
    const label=hasWorld
      ? `X ${Number(wx.x).toFixed(2)}  Y ${Number(wx.y).toFixed(2)}  Z ${Number(wx.z||0).toFixed(2)}`
      : `X ${x.toFixed(1)}  Y ${y.toFixed(1)}  Z ${Number((wx.z!==undefined&&wx.z!==null)?wx.z:readCalibration().target_height).toFixed(1)}`;
    const lx=Math.min(x+10,440), ly=Math.max(8,Math.min(y-22,456));
    ctx.strokeStyle='#ff1744';ctx.lineWidth=2;
    ctx.beginPath();ctx.moveTo(x-12,y);ctx.lineTo(x+12,y);ctx.moveTo(x,y-12);ctx.lineTo(x,y+12);ctx.stroke();
    ctx.fillStyle='rgba(0,0,0,0.66)';
    ctx.fillRect(lx-4,ly-3,196,20);
    ctx.fillStyle='#fff';
    ctx.fillText(label,lx,ly);
  });
  ctx.restore();
}
renderInputs(); loadInitialCalibration().then(loadStatus); setInterval(loadStatus,1000); setInterval(drawOverlay,250);
</script>
</body>
</html>"""


def make_handler(state, tcp_output):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def send_json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def read_json(self):
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            return json.loads(raw.decode("utf-8")) if raw else {}

        def do_GET(self):
            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                body = INDEX_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/status":
                self.send_json(state.snapshot())
                return
            if path == "/api/calibration":
                self.send_json(state.calibration)
                return
            if path == "/snapshot_raw.jpg":
                with state.cond:
                    jpeg = state.raw_jpeg
                if not jpeg:
                    self.send_error(503)
                    return
                self.send_response(200)
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(jpeg)))
                self.end_headers()
                self.wfile.write(jpeg)
                return
            if path != "/stream.mjpg":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Age", "0")
            self.send_header("Cache-Control", "no-cache, private")
            self.send_header("Pragma", "no-cache")
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.end_headers()
            last_id = -1
            while True:
                with state.cond:
                    state.cond.wait_for(lambda: state.frame_id != last_id or state.error, timeout=2.0)
                    jpeg = state.jpeg
                    last_id = state.frame_id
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

        def do_POST(self):
            path = urlparse(self.path).path
            if path == "/api/calibration":
                data = self.read_json()
                state.set_calibration(data)
                self.send_json({"ok": True, "calibration": state.calibration})
                return
            if path == "/api/send_latest":
                snap = state.snapshot()
                payload = {
                    "type": "seal_sorting_result",
                    "timestamp": time.time(),
                    "count": len(snap["targets"]),
                    "sort": snap["targets"][0].get("sort", {}) if snap["targets"] else {},
                    "targets": snap["targets"],
                }
                try:
                    tcp_output.send(payload)
                    self.send_json({"ok": True, "sent": payload})
                except Exception as exc:
                    self.send_json({"ok": False, "error": str(exc), "payload": payload}, code=500)
                return
            if path == "/api/reset_sorting":
                state.reset_sorting()
                self.send_json({"ok": True, "sorting": state.snapshot()["sorting"]})
                return
            self.send_error(404)

    return Handler


def parse_args():
    parser = argparse.ArgumentParser(description="RDK X5 MIPI vision grasp frontend service")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--model", default="seal_yolov8n_best.onnx")
    parser.add_argument("--backend", default="auto", choices=["auto", "onnx", "bpu"])
    parser.add_argument("--classes", default="dataset/labels/classes.txt")
    parser.add_argument("--calibration", default="/tmp/rdk_seal_sorting/grasp_calibration.json")
    parser.add_argument("--input-size", type=int, default=640)
    parser.add_argument("--class-num", type=int, default=3)
    parser.add_argument("--reg-max", type=int, default=16)
    parser.add_argument("--strides", type=int, nargs="+", default=[8, 16, 32])
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--iou", type=float, default=0.45)
    parser.add_argument("--detect-interval", type=int, default=5)
    parser.add_argument("--max-targets", type=int, default=1)
    parser.add_argument("--require-calibration", action="store_true")
    parser.add_argument("--tcp-enable", action="store_true")
    parser.add_argument("--tcp-host", default="127.0.0.1")
    parser.add_argument("--tcp-port", type=int, default=6000)
    parser.add_argument("--tcp-timeout", type=float, default=1.0)
    parser.add_argument("--send-interval", type=float, default=0.5)
    parser.add_argument("--sort-debounce", type=float, default=0.8)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--sensor-width", type=int, default=1920)
    parser.add_argument("--sensor-height", type=int, default=1080)
    parser.add_argument("--pipe-id", type=int, default=1)
    parser.add_argument("--video-index", type=int, default=-1)
    parser.add_argument("--fps", type=int, default=-1)
    parser.add_argument("--channel", type=int, default=2)
    parser.add_argument("--warmup", type=float, default=1.0)
    parser.add_argument("--jpeg-quality", type=int, default=80)
    parser.add_argument("--photo-trigger-enable", action="store_true",
                        help="enable photoelectric gate capture mode")
    parser.add_argument("--photo-trigger-backend", default="disabled",
                        choices=["disabled", "sim", "file", "sysfs", "gpiod"],
                        help="photoelectric gate input backend")
    parser.add_argument("--photo-trigger-pin", type=int, default=None,
                        help="GPIO number/line offset for sysfs or gpiod backend")
    parser.add_argument("--photo-trigger-chip", default="gpiochip0",
                        help="gpiod chip name for photoelectric gate")
    parser.add_argument("--photo-trigger-file", default=None,
                        help="file backend path; content 1 means blocked/active")
    parser.add_argument("--photo-trigger-active-low", action="store_true",
                        help="invert photoelectric gate input logic")
    parser.add_argument("--photo-trigger-debounce", type=float, default=0.03,
                        help="photoelectric gate debounce seconds")
    parser.add_argument("--photo-trigger-edge", default="rising",
                        choices=["rising", "falling", "both", "level"],
                        help="which signal transition triggers capture")
    parser.add_argument("--photo-trigger-delay", type=float, default=0.0,
                        help="delay seconds after trigger before taking photo")
    parser.add_argument("--photo-trigger-cooldown", type=float, default=0.4,
                        help="minimum seconds between two trigger captures")
    parser.add_argument("--photo-trigger-result-hold", type=float, default=1.2,
                        help="seconds to keep last trigger result on stream")
    parser.add_argument("--photo-trigger-save-dir", default="/userdata/rdk_seal_sorting/trigger_captures",
                        help="directory for triggered raw/detection photos")
    parser.add_argument("--photo-trigger-sim-period", type=float, default=2.0,
                        help="simulated trigger period")
    parser.add_argument("--photo-trigger-sim-active-time", type=float, default=0.15,
                        help="simulated trigger active duration")
    return parser.parse_args()


def main():
    args = parse_args()
    state = SharedState(args.calibration)
    stop_event = threading.Event()
    tcp_output = TcpOutput(args.tcp_host, args.tcp_port, args.tcp_timeout)
    worker = threading.Thread(target=vision_loop, args=(args, state, stop_event), daemon=True)
    worker.start()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(state, tcp_output))
    print("Vision grasp service listening on http://%s:%d" % (args.host, args.port), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        server.shutdown()


if __name__ == "__main__":
    main()
