import os
import json


DEFAULT_CONFIG = {
    'x_min': 100.0,   # mm
    'x_max': 400.0,   # mm
    'y_min': 0.0,     # mm
    'y_max': 300.0,   # mm
    'z_pick': 30.0    # mm
}


def load_config(path='robot_config.json'):
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
                DEFAULT_CONFIG.update(cfg)
        except Exception:
            pass
    return DEFAULT_CONFIG


def map_bbox_to_robot(bbox, frame_shape, config=None):
    """Map image bbox to robot workspace coordinates (simple linear mapping).

    bbox: [x1,y1,x2,y2]
    frame_shape: (h, w)
    returns: {'x_mm','y_mm','z_mm','image_center':[cx,cy]}
    """
    if config is None:
        config = load_config()
    h, w = frame_shape
    x1, y1, x2, y2 = bbox
    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0

    nx = max(0.0, min(1.0, cx / float(max(1, w))))
    ny = max(0.0, min(1.0, cy / float(max(1, h))))

    rx = config['x_min'] + nx * (config['x_max'] - config['x_min'])
    ry = config['y_min'] + ny * (config['y_max'] - config['y_min'])
    rz = config.get('z_pick', 30.0)

    return {'x_mm': float(rx), 'y_mm': float(ry), 'z_mm': float(rz), 'image_center': [float(cx), float(cy)]}


def make_pick_command(bbox, frame_shape, cls_name=None, score=None, config=None, track_id=None):
    pos = map_bbox_to_robot(bbox, frame_shape, config=config)
    cmd = {
        'type': 'pick',
        'class': cls_name,
        'score': float(score) if score is not None else None,
        'track_id': int(track_id) if track_id is not None else None,
        'robot_pos': pos,
    }
    return cmd
