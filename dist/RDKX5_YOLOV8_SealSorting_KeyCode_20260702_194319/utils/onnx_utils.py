import cv2
import numpy as np


def preprocess(img, input_size=640):
    h0, w0 = img.shape[:2]
    r = input_size / max(h0, w0)
    new_unpad = (int(round(w0 * r)), int(round(h0 * r)))
    dw = input_size - new_unpad[0]
    dh = input_size - new_unpad[1]
    dw /= 2
    dh /= 2
    img_resized = cv2.resize(img, new_unpad, interpolation=cv2.INTER_LINEAR)
    top, bottom = int(round(dh-0.1)), int(round(dh+0.1))
    left, right = int(round(dw-0.1)), int(round(dw+0.1))
    img_padded = cv2.copyMakeBorder(img_resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114,114,114))
    img_padded = img_padded.astype(np.float32) / 255.0
    img_padded = img_padded[:, :, ::-1].transpose(2,0,1)[None, :]
    return img_padded, r, dw, dh


def nms(boxes, scores, iou_threshold=0.45):
    if len(boxes) == 0:
        return []
    x1 = boxes[:,0]
    y1 = boxes[:,1]
    x2 = boxes[:,2]
    y2 = boxes[:,3]

    areas = (x2 - x1) * (y2 - y1)
    order = scores.argsort()[::-1]

    keep = []
    while order.size > 0:
        i = order[0]
        keep.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])

        w = np.maximum(0.0, xx2 - xx1)
        h = np.maximum(0.0, yy2 - yy1)
        inter = w * h
        iou = inter / (areas[i] + areas[order[1:]] - inter)
        inds = np.where(iou <= iou_threshold)[0]
        order = order[inds + 1]
    return keep


def _normalize_yolo_output(output):
    """Return YOLO predictions as (N, attributes).

    Ultralytics YOLO exports are commonly either (1, N, C) or
    (1, C, N). This helper keeps the postprocess path portable across
    YOLOv8 ONNX variants used on PC and RDK X5.
    """
    output = np.asarray(output)
    if output.ndim == 3:
        output = output[0]
    if output.ndim != 2:
        raise ValueError('Unsupported model output shape: {}'.format(output.shape))

    # YOLOv8 ONNX often exports as (84, 8400); transpose to (8400, 84).
    if output.shape[0] < output.shape[1] and output.shape[0] <= 256:
        output = output.T
    return output


def postprocess(output, orig_shape, input_size=640, conf_thres=0.25, iou_thres=0.45, r=None, pad_w=0, pad_h=0):
    # output shape examples: (1, N, 85), (N, 85), (1, 84, 8400)
    output = _normalize_yolo_output(output)
    if output.shape[1] < 6:
        return []

    boxes = output[:, :4].copy()  # x_center, y_center, w, h (in padded input scale)
    attrs = output.shape[1]
    if attrs == 5:
        return []

    # YOLOv5 COCO-style output: xywh + objectness + class scores.
    # YOLOv8 output: xywh + class scores, no separate objectness. Custom
    # 3-class YOLOv8 models commonly export as 7 attributes.
    if attrs == 85:
        obj_scores = output[:, 4]
        class_logits = output[:, 5:]
        classes = np.argmax(class_logits, axis=1)
        class_scores = np.max(class_logits, axis=1)
        scores = obj_scores * class_scores
    else:
        class_logits = output[:, 4:]
        classes = np.argmax(class_logits, axis=1)
        scores = np.max(class_logits, axis=1)

    mask = scores > conf_thres
    if not mask.any():
        return []
    boxes = boxes[mask]
    scores = scores[mask]
    classes = classes[mask]

    # If r/pad not provided, compute from orig_shape and input_size to map back
    h0, w0 = orig_shape
    if r is None:
        r = input_size / max(h0, w0)
        new_w, new_h = int(round(w0 * r)), int(round(h0 * r))
        pad_w = (input_size - new_w) / 2
        pad_h = (input_size - new_h) / 2

    # map boxes from padded input space back to original image
    cx = boxes[:, 0]
    cy = boxes[:, 1]
    w = boxes[:, 2]
    h = boxes[:, 3]

    x1 = (cx - w/2 - pad_w) / r
    y1 = (cy - h/2 - pad_h) / r
    x2 = (cx + w/2 - pad_w) / r
    y2 = (cy + h/2 - pad_h) / r

    # clip
    x1 = np.clip(x1, 0, w0 - 1)
    y1 = np.clip(y1, 0, h0 - 1)
    x2 = np.clip(x2, 0, w0 - 1)
    y2 = np.clip(y2, 0, h0 - 1)

    xyxy = np.stack([x1, y1, x2, y2], axis=1)

    keep_inds = nms(xyxy, scores, iou_threshold=iou_thres)
    results = []
    for i in keep_inds:
        x1, y1, x2, y2 = xyxy[i]
        results.append((float(x1), float(y1), float(x2), float(y2), float(scores[i]), int(classes[i])))
    return results
