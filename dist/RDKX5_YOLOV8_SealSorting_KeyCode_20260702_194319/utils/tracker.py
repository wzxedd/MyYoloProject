import numpy as np


def iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    interW = max(0.0, xB - xA)
    interH = max(0.0, yB - yA)
    interArea = interW * interH
    areaA = max(0.0, boxA[2] - boxA[0]) * max(0.0, boxA[3] - boxA[1])
    areaB = max(0.0, boxB[2] - boxB[0]) * max(0.0, boxB[3] - boxB[1])
    denom = areaA + areaB - interArea
    if denom <= 0:
        return 0.0
    return interArea / denom


class Track:
    def __init__(self, tid, bbox, cls, score):
        self.id = int(tid)
        self.bbox = np.array(bbox, dtype=float)
        self.cls = int(cls)
        self.score = float(score)
        self.lost = 0

    def to_dict(self):
        x1, y1, x2, y2 = self.bbox.tolist()
        return {'id': self.id, 'bbox': [x1, y1, x2, y2], 'cls': self.cls, 'score': self.score}


class SimpleTracker:
    def __init__(self, iou_threshold=0.3, max_lost=3):
        self.iou_threshold = iou_threshold
        self.max_lost = max_lost
        self.tracks = []
        self._next_id = 1

    def update(self, detections):
        """
        detections: list of (x1,y1,x2,y2,score,cls)
        returns list of Track objects
        """
        if len(self.tracks) == 0:
            for det in detections:
                tr = Track(self._next_id, det[:4], det[5], det[4])
                self._next_id += 1
                self.tracks.append(tr)
            return self.tracks

        matched_det = set()
        # Greedy matching: assign each existing track best detection
        for tr in self.tracks:
            best_iou = 0.0
            best_j = -1
            for j, det in enumerate(detections):
                if j in matched_det:
                    continue
                i = iou(tr.bbox, det[:4])
                if i > best_iou:
                    best_iou = i
                    best_j = j
            if best_j >= 0 and best_iou >= self.iou_threshold:
                det = detections[best_j]
                tr.bbox = np.array(det[:4], dtype=float)
                tr.score = float(det[4])
                tr.cls = int(det[5])
                tr.lost = 0
                matched_det.add(best_j)
            else:
                tr.lost += 1

        # remove lost tracks
        self.tracks = [t for t in self.tracks if t.lost <= self.max_lost]

        # add unmatched detections as new tracks
        for j, det in enumerate(detections):
            if j in matched_det:
                continue
            tr = Track(self._next_id, det[:4], det[5], det[4])
            self._next_id += 1
            self.tracks.append(tr)

        return self.tracks
