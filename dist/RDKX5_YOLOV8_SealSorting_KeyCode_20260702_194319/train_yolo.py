"""
Wrapper to run YOLOv8 training via Ultralytics API if installed.

Usage:
  python train_yolo.py --weights yolov8n.pt --data data.yaml --epochs 50 --imgsz 640
"""
import argparse
import os


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--weights', default='yolov8n.pt')
    parser.add_argument('--data', default='data.yaml')
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--imgsz', type=int, default=640)
    parser.add_argument('--batch', type=int, default=8)
    parser.add_argument('--device', default='cpu')
    args = parser.parse_args()

    try:
        from ultralytics import YOLO
    except Exception as e:
        print('Ultralytics not installed. Install with: pip install ultralytics')
        raise

    if not os.path.exists(args.data):
        raise FileNotFoundError('data.yaml not found: ' + args.data)

    print('Starting training: weights=', args.weights, 'data=', args.data)
    model = YOLO(args.weights)
    model.train(data=args.data, epochs=args.epochs, imgsz=args.imgsz, batch=args.batch, device=args.device)


if __name__ == '__main__':
    main()
