"""
Auto-label images using an ONNX model and save YOLO-format label files.

Usage:
  python auto_label.py --model yolov8n.onnx --images dataset/images/train --labels dataset/labels/train --conf 0.25

This produces/overwrites label files named <image_basename>.txt under the labels directory.
"""
import os
import cv2
import argparse
import numpy as np
import onnxruntime as ort

from utils.onnx_utils import preprocess, postprocess


def ensure_dir(p):
    if not os.path.exists(p):
        os.makedirs(p)


def xyxy_to_yolo_norm(x1, y1, x2, y2, w_img, h_img):
    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0
    w = x2 - x1
    h = y2 - y1
    return cx / w_img, cy / h_img, w / w_img, h / h_img


def auto_label_folder(sess, images_dir, labels_dir, input_size=640, conf=0.25, iou=0.45, overwrite=False, preview_dir=None):
    ensure_dir(labels_dir)
    if preview_dir:
        ensure_dir(preview_dir)

    input_name = sess.get_inputs()[0].name

    imgs = [f for f in os.listdir(images_dir) if f.lower().endswith(('.jpg','.png','.jpeg'))]
    imgs.sort()
    for img_fn in imgs:
        img_path = os.path.join(images_dir, img_fn)
        base = os.path.splitext(img_fn)[0]
        label_path = os.path.join(labels_dir, base + '.txt')
        # if label exists and is non-empty and not overwriting, skip
        if os.path.exists(label_path) and not overwrite:
            try:
                if os.path.getsize(label_path) > 0:
                    print('Skip existing (non-empty)', label_path)
                    continue
                else:
                    print('Will write (was empty)', label_path)
            except Exception:
                pass

        img = cv2.imread(img_path)
        if img is None:
            print('Failed read', img_path)
            continue
        h0, w0 = img.shape[:2]
        img_in, r, dw, dh = preprocess(img, input_size)
        outputs = sess.run(None, {input_name: img_in})
        dets = postprocess(outputs[0], (h0, w0), input_size, conf, iou, r=r, pad_w=dw, pad_h=dh)

        lines = []
        for x1, y1, x2, y2, score, cls in dets:
            xc, yc, wn, hn = xyxy_to_yolo_norm(x1, y1, x2, y2, w0, h0)
            lines.append(f"{int(cls)} {xc:.6f} {yc:.6f} {wn:.6f} {hn:.6f}\n")

        # write labels (empty file if none)
        with open(label_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)

        # preview image
        if preview_dir is not None:
            vis = img.copy()
            for x1, y1, x2, y2, score, cls in dets:
                cv2.rectangle(vis, (int(x1), int(y1)), (int(x2), int(y2)), (0,255,0), 2)
                cv2.putText(vis, f"{int(cls)}:{score:.2f}", (int(x1), int(y1)-6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0),2)
            cv2.imwrite(os.path.join(preview_dir, base + '.jpg'), vis)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', default='yolov8n.onnx')
    parser.add_argument('--images', default='dataset/images/train')
    parser.add_argument('--labels', default='dataset/labels/train')
    parser.add_argument('--input-size', type=int, default=640)
    parser.add_argument('--conf', type=float, default=0.25)
    parser.add_argument('--iou', type=float, default=0.45)
    parser.add_argument('--overwrite', action='store_true')
    parser.add_argument('--preview', default=None, help='folder to save preview images')
    args = parser.parse_args()

    if not os.path.exists(args.model):
        raise FileNotFoundError('Model not found: ' + args.model)
    if not os.path.exists(args.images):
        raise FileNotFoundError('Images folder not found: ' + args.images)

    print('Load model', args.model)
    sess = ort.InferenceSession(args.model, providers=['CPUExecutionProvider'])

    auto_label_folder(sess, args.images, args.labels, input_size=args.input_size, conf=args.conf, iou=args.iou, overwrite=args.overwrite, preview_dir=args.preview)

    print('Auto-labeling done for', args.images)


if __name__ == '__main__':
    main()
