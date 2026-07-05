from dataclasses import dataclass


def _clamp(value, low=0.0, high=1.0):
    return max(low, min(high, float(value)))


@dataclass
class EdgeFusionConfig:
    enabled: bool = True
    threshold: float = 0.65
    min_track_hits: int = 2
    trigger_band: float = 0.20
    score_weight: float = 0.55
    stability_weight: float = 0.20
    line_weight: float = 0.15
    sensor_weight: float = 0.10


class EdgeFusionEngine:
    """Fuse detection, tracking, trigger-line and sensor cues on-device.

    The output is intentionally small and JSON-friendly so it can be attached to
    actuator commands and inspected from the edge service logs.
    """

    def __init__(self, config=None):
        self.config = config or EdgeFusionConfig()
        self._hits = {}

    def reset_missing(self, active_track_ids):
        active = {int(tid) for tid in active_track_ids}
        for tid in list(self._hits):
            if tid not in active:
                del self._hits[tid]

    def evaluate(self, track, frame_shape, trigger_y, sensor_active=False, sensor_gate=True):
        cfg = self.config
        h, _w = frame_shape[:2]
        x1, y1, x2, y2 = track.bbox.tolist()
        cy = (y1 + y2) / 2.0
        trigger_line = float(h) * float(trigger_y)
        crossed = cy >= trigger_line

        tid = int(track.id)
        self._hits[tid] = self._hits.get(tid, 0) + 1
        hits = self._hits[tid]

        band_px = max(float(h) * max(cfg.trigger_band, 1e-3), 1.0)
        line_score = _clamp((cy - trigger_line) / band_px)
        stability_score = _clamp(hits / float(max(cfg.min_track_hits, 1)))
        detection_score = _clamp(track.score)
        sensor_score = 1.0 if sensor_gate else 0.0

        fused_score = (
            detection_score * cfg.score_weight
            + stability_score * cfg.stability_weight
            + line_score * cfg.line_weight
            + sensor_score * cfg.sensor_weight
        )

        reasons = []
        if not crossed:
            reasons.append("before_trigger_line")
        if hits < cfg.min_track_hits:
            reasons.append("track_not_stable")
        if not sensor_gate:
            reasons.append("sensor_gate_closed")
        if fused_score < cfg.threshold:
            reasons.append("low_fusion_score")

        allowed = cfg.enabled and not reasons
        if not cfg.enabled:
            allowed = crossed and bool(sensor_gate)
            reasons = [] if allowed else reasons

        return {
            "enabled": bool(cfg.enabled),
            "allow": bool(allowed),
            "score": round(float(fused_score), 4),
            "threshold": float(cfg.threshold),
            "track_hits": int(hits),
            "min_track_hits": int(cfg.min_track_hits),
            "detection_score": round(float(detection_score), 4),
            "stability_score": round(float(stability_score), 4),
            "line_score": round(float(line_score), 4),
            "sensor_score": round(float(sensor_score), 4),
            "sensor_active": bool(sensor_active),
            "sensor_gate": bool(sensor_gate),
            "crossed_trigger_line": bool(crossed),
            "reason": "pass" if allowed else ",".join(reasons),
        }
