"""
Export YOLOv8 PyTorch weights to ONNX, optionally simplify and quantize.
Usage examples:
  python export_yolov8.py --weights runs/detect/train/weights/best.pt --onnx yolov8n.onnx --imgsz 640

Dependencies (optional): ultralytics, onnx, onnxsim, onnxruntime
"""
import argparse
import os
import subprocess


def run(cmd):
    print('>',' '.join(cmd))
    subprocess.check_call(cmd)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--weights', required=True)
    parser.add_argument('--onnx', default='yolov8n.onnx')
    parser.add_argument('--imgsz', type=int, default=640)
    parser.add_argument('--opset', type=int, default=12)
    parser.add_argument('--simplify', action='store_true')
    parser.add_argument('--quantize', action='store_true')
    args = parser.parse_args()

    weights = args.weights
    onnx_out = args.onnx

    # Try ultralytics export command if available
    try:
        from ultralytics import YOLO
        print('Using ultralytics export API')
        model = YOLO(weights)
        model.export(format='onnx', imgsz=args.imgsz, opset=args.opset, verbose=False, simplify=False, save_dir='.')
        # ultralytics will name the file; move if needed
        if not os.path.exists(onnx_out):
            # try common output name
            cand = os.path.splitext(os.path.basename(weights))[0] + '.onnx'
            if os.path.exists(cand):
                os.replace(cand, onnx_out)
    except Exception as e:
        print('ultralytics export failed or not installed:', e)
        # fallback to CLI if installed
        try:
            run(['yolo', 'export', 'model='+weights, 'format=onnx', f'imgsz={args.imgsz}', f'opset={args.opset}'])
        except Exception as e2:
            print('Fallback yolo export failed:', e2)
            raise

    print('ONNX exported to', onnx_out)

    if args.simplify:
        try:
            import onnx
            from onnxsim import simplify
            print('Simplifying ONNX...')
            model_onnx = onnx.load(onnx_out)
            model_simp, check = simplify(model_onnx, input_shapes={'images': [1, 3, args.imgsz, args.imgsz]})
            assert check
            simp_out = os.path.splitext(onnx_out)[0] + '_simp.onnx'
            onnx.save(model_simp, simp_out)
            onnx_out = simp_out
            print('Simplified saved to', simp_out)
        except Exception as e:
            print('ONNX simplify failed (install onnx and onnxsim to enable):', e)

    if args.quantize:
        try:
            from onnxruntime.quantization import quantize_dynamic, QuantType
            q_out = os.path.splitext(onnx_out)[0] + '_q.onnx'
            print('Applying dynamic quantization...')
            quantize_dynamic(onnx_out, q_out, weight_type=QuantType.QInt8)
            onnx_out = q_out
            print('Quantized model saved to', q_out)
        except Exception as e:
            print('Quantization failed (install onnxruntime-tools):', e)

    print('Final ONNX:', onnx_out)


if __name__ == '__main__':
    main()
