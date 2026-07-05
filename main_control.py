import os
import time
import argparse

import cv2

from utils.onnx_utils import preprocess, postprocess
from utils.tracker import SimpleTracker
from utils.edge_fusion import EdgeFusionConfig, EdgeFusionEngine
from ros_bridge import DetectionBridge

from camera_mipi import Camera
from camera_rdk_mipi import RdkMipiCamera
from actuator import TCPActuatorClient, SimActuator
from robot_mapper import make_pick_command
from hardware_io import DigitalInput, DigitalOutput, ConveyorMotor


class NullBridge:
    def publish(self, dets):
        pass

    def publish_robot_cmd(self, cmd_payload):
        pass


def load_classes(path):
    if path and os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return [x.strip() for x in f.read().splitlines() if x.strip()]
    return ['semi-finished product', 'brown', 'black']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', default='yolov8n.onnx')
    parser.add_argument('--camera', type=int, default=0)
    parser.add_argument('--input-size', type=int, default=640)
    parser.add_argument('--conf', type=float, default=0.25)
    parser.add_argument('--iou', type=float, default=0.45)
    parser.add_argument('--classes', default='dataset/labels/classes.txt')
    parser.add_argument('--actuator-host', default='127.0.0.1')
    parser.add_argument('--actuator-port', type=int, default=6000)
    parser.add_argument('--debounce', type=float, default=1.0, help='seconds between actions per class')
    parser.add_argument('--trigger-y', type=float, default=0.8, help='normalized Y threshold (0-1) to trigger actuator')
    parser.add_argument('--no-display', action='store_true')
    parser.add_argument('--camera-backend', default='opencv', choices=['opencv', 'rdk-mipi'], help='camera backend')
    parser.add_argument('--gst', default=None, help='GStreamer pipeline for MIPI CSI camera')
    parser.add_argument('--mipi-width', type=int, default=640, help='RDK MIPI output width')
    parser.add_argument('--mipi-height', type=int, default=480, help='RDK MIPI output height')
    parser.add_argument('--mipi-sensor-width', type=int, default=1920, help='RDK MIPI sensor/raw width')
    parser.add_argument('--mipi-sensor-height', type=int, default=1080, help='RDK MIPI sensor/raw height')
    parser.add_argument('--mipi-pipe-id', type=int, default=0, help='RDK MIPI pipeline id')
    parser.add_argument('--mipi-video-index', type=int, default=-1, help='RDK MIPI video index; -1 means auto')
    parser.add_argument('--mipi-fps', type=int, default=-1, help='RDK MIPI fps; -1 means default')
    parser.add_argument('--mipi-channel', type=int, default=2, help='RDK MIPI output channel')
    parser.add_argument('--simulate-actuator', action='store_true', help='Simulate actuator commands instead of sending TCP')
    parser.add_argument('--simulate-detections', action='store_true', help='Run synthetic detections for testing without model/onnx')
    parser.add_argument('--disable-bridge', action='store_true', help='Do not publish detections/commands to ROS or TCP bridge')
    parser.add_argument('--max-frames', type=int, default=0, help='Stop after N frames; 0 means run forever')
    parser.add_argument('--sensor-backend', default='disabled', choices=['disabled', 'sim', 'file', 'sysfs', 'gpiod'],
                        help='E3Z-D62 photoelectric sensor input backend')
    parser.add_argument('--sensor-pin', type=int, default=None, help='GPIO line number for sensor input')
    parser.add_argument('--sensor-chip', default='gpiochip0', help='gpiod chip name for sensor input')
    parser.add_argument('--sensor-file', default=None, help='file backend path containing 0/1 sensor state')
    parser.add_argument('--sensor-active-low', action='store_true', help='invert E3Z-D62 input logic')
    parser.add_argument('--sensor-debounce', type=float, default=0.03, help='sensor debounce time in seconds')
    parser.add_argument('--sensor-sim-period', type=float, default=2.0, help='simulated sensor pulse period')
    parser.add_argument('--sensor-sim-active-time', type=float, default=0.25, help='simulated sensor active duration')
    parser.add_argument('--require-sensor', action='store_true',
                        help='only trigger sorting when the photoelectric sensor is active')
    parser.add_argument('--sensor-hold-time', type=float, default=0.4,
                        help='seconds to keep the sensor gate active after the last sensor pulse')
    parser.add_argument('--fusion-mode', default='score', choices=['score', 'off'],
                        help='AI edge fusion mode for detection/tracking/sensor trigger decisions')
    parser.add_argument('--fusion-threshold', type=float, default=0.65,
                        help='minimum fused decision score before actuator trigger')
    parser.add_argument('--fusion-min-track-hits', type=int, default=2,
                        help='minimum consecutive tracked frames before actuator trigger')
    parser.add_argument('--fusion-trigger-band', type=float, default=0.20,
                        help='normalized distance after trigger line used by edge fusion scoring')
    parser.add_argument('--motor-backend', default='disabled',
                        choices=['disabled', 'sim', 'file', 'sysfs', 'gpiod', 'command'],
                        help='conveyor motor enable output backend')
    parser.add_argument('--motor-pin', type=int, default=None, help='GPIO line number for conveyor motor enable')
    parser.add_argument('--motor-chip', default='gpiochip0', help='gpiod chip name for motor output')
    parser.add_argument('--motor-file', default=None, help='file backend path to write motor enable 0/1')
    parser.add_argument('--motor-active-low', action='store_true', help='invert motor enable output logic')
    parser.add_argument('--motor-on-command', default=None, help='shell command to start conveyor motor')
    parser.add_argument('--motor-off-command', default=None, help='shell command to stop conveyor motor')
    parser.add_argument('--motor-auto-start', action='store_true', help='start conveyor motor when main loop starts')
    parser.add_argument('--keep-motor-on-exit', action='store_true', help='leave conveyor motor output unchanged on program exit')
    args = parser.parse_args()

    sess = None
    if not args.simulate_detections:
        if not os.path.exists(args.model):
            raise FileNotFoundError('Model not found: ' + args.model)
        print('Loading model', args.model)
        import onnxruntime as ort
        sess = ort.InferenceSession(args.model, providers=['CPUExecutionProvider'])

    # Open camera only when not running synthetic detection mode
    cap = None
    if not args.simulate_detections:
        if args.camera_backend == 'rdk-mipi':
            cap = RdkMipiCamera(
                width=args.mipi_width,
                height=args.mipi_height,
                sensor_width=args.mipi_sensor_width,
                sensor_height=args.mipi_sensor_height,
                pipe_id=args.mipi_pipe_id,
                video_index=args.mipi_video_index,
                fps=args.mipi_fps,
                channel=args.mipi_channel,
            )
        elif args.gst:
            cap = Camera(source=args.camera, gst_pipeline=args.gst, width=args.input_size, height=args.input_size)
        else:
            cap = Camera(source=args.camera, width=args.input_size, height=args.input_size)
        if not cap.is_opened():
            raise RuntimeError('Cannot open camera (backend={}, source={})'.format(args.camera_backend, args.camera if not args.gst else 'gst'))

    classes = load_classes(args.classes)

    bridge = NullBridge() if args.disable_bridge else DetectionBridge()
    last_action = {}  # keyed by track id
    tracker = SimpleTracker(iou_threshold=0.3, max_lost=3)
    fusion = EdgeFusionEngine(EdgeFusionConfig(
        enabled=args.fusion_mode != 'off',
        threshold=args.fusion_threshold,
        min_track_hits=args.fusion_min_track_hits,
        trigger_band=args.fusion_trigger_band,
    ))

    # actuator client: TCP to hardware or simulation
    if args.simulate_actuator:
        actuator = SimActuator()
    else:
        actuator = TCPActuatorClient(host=args.actuator_host, port=args.actuator_port)

    sensor = DigitalInput(
        backend=args.sensor_backend,
        pin=args.sensor_pin,
        chip=args.sensor_chip,
        active_low=args.sensor_active_low,
        debounce=args.sensor_debounce,
        file_path=args.sensor_file,
        sim_period=args.sensor_sim_period,
        sim_active_time=args.sensor_sim_active_time,
    )
    motor_output = DigitalOutput(
        backend=args.motor_backend,
        pin=args.motor_pin,
        chip=args.motor_chip,
        active_low=args.motor_active_low,
        file_path=args.motor_file,
        on_command=args.motor_on_command,
        off_command=args.motor_off_command,
    )
    conveyor = ConveyorMotor(output=motor_output, auto_start=args.motor_auto_start)
    last_sensor_active = 0.0

    try:
        # synthetic detection state (if requested)
        synth_objs = None
        if args.simulate_detections:
            # create one synthetic object per class
            frame_h = 480
            frame_w = 640
            synth_objs = []
            for i, _c in enumerate(classes):
                synth_objs.append({'cx': frame_w * (0.2 + 0.6 * (i / max(1, len(classes)-1))), 'cy': -50.0, 'w': 80, 'h': 80, 'cls': i, 'vy': 6.0 + i})

        frame_count = 0
        while True:
            frame_count += 1
            if args.max_frames and frame_count > args.max_frames:
                break

            sensor_active = sensor.is_active()
            if sensor_active:
                last_sensor_active = time.time()
            sensor_gate = (
                not args.require_sensor
                or sensor_active
                or (time.time() - last_sensor_active <= args.sensor_hold_time)
            )

            if args.simulate_detections:
                # create blank frame for drawing/visualization
                frame_h = frame_h if 'frame_h' in locals() else 480
                frame_w = frame_w if 'frame_w' in locals() else 640
                import numpy as _np
                frame = _np.zeros((frame_h, frame_w, 3), dtype=_np.uint8)
                ret = True
            else:
                ret, frame = cap.read()
                if not ret:
                    print('Camera read failed; exiting main loop')
                    break
                frame_h, frame_w = frame.shape[:2]

            if args.simulate_detections:
                dets = []
                for obj in synth_objs:
                    obj['cy'] += obj['vy']
                    if obj['cy'] - obj['h']/2 > frame_h + 50:
                        obj['cy'] = -50.0
                    x1 = obj['cx'] - obj['w']/2
                    y1 = obj['cy'] - obj['h']/2
                    x2 = obj['cx'] + obj['w']/2
                    y2 = obj['cy'] + obj['h']/2
                    dets.append((x1, y1, x2, y2, 0.9, obj['cls']))
            else:
                img, r, dw, dh = preprocess(frame, args.input_size)
                input_name = sess.get_inputs()[0].name
                outputs = sess.run(None, {input_name: img})
                dets = postprocess(outputs[0], frame.shape[:2], args.input_size, args.conf, args.iou, r=r, pad_w=dw, pad_h=dh)

            now = time.time()
            # publish detections always
            if dets:
                bridge.publish(dets)

            # update tracker and decide triggering based on track position
            tracks = tracker.update(dets)
            fusion.reset_missing([tr.id for tr in tracks])
            fusion_results = {}
            frame_h, frame_w = frame.shape[:2]
            for tr in tracks:
                x1, y1, x2, y2 = tr.bbox.tolist()
                cx = (x1 + x2) / 2.0
                cy = (y1 + y2) / 2.0
                fusion_result = fusion.evaluate(
                    tr,
                    frame.shape[:2],
                    args.trigger_y,
                    sensor_active=sensor_active,
                    sensor_gate=sensor_gate,
                )
                fusion_results[tr.id] = fusion_result
                # trigger when fused edge decision passes
                if fusion_result['allow']:
                    now = time.time()
                    if now - last_action.get(tr.id, 0) < args.debounce:
                        continue
                    last_action[tr.id] = now
                    cls = int(tr.cls)
                    if cls < 0 or cls >= len(classes):
                        continue
                    cname = classes[cls]
                    # build structured robot pick command
                    pick_cmd = make_pick_command(tr.bbox.tolist(), (frame_h, frame_w), cls_name=cname, score=tr.score, track_id=tr.id)
                    pick_cmd['sensor'] = {
                        'backend': args.sensor_backend,
                        'active': bool(sensor_active),
                        'gate': bool(sensor_gate),
                        'hold_time': args.sensor_hold_time,
                    }
                    pick_cmd['conveyor'] = {
                        'motor_backend': args.motor_backend,
                        'motor_enabled': bool(conveyor.enabled),
                    }
                    pick_cmd['edge_fusion'] = fusion_result
                    print(
                        f'Trigger action for track {tr.id} class {cname}: '
                        f'pick at {pick_cmd["robot_pos"]} '
                        f'(det={tr.score:.2f}, fusion={fusion_result["score"]:.2f})'
                    )
                    # publish to ROS/TCP bridge
                    try:
                        bridge.publish_robot_cmd(pick_cmd)
                    except Exception:
                        pass
                    actuator.send(pick_cmd)

            # display
            if not args.no_display:
                # draw tracks (persistent ids)
                for tr in tracker.tracks:
                    x1, y1, x2, y2 = [int(v) for v in tr.bbox.tolist()]
                    fusion_result = fusion_results.get(tr.id, {'score': 0.0})
                    label = f"ID{tr.id}:{classes[tr.cls]} det={tr.score:.2f} fuse={fusion_result['score']:.2f}"
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0,255,0), 2)
                    cv2.putText(frame, label, (x1, y1-6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0),2)
                # draw trigger line
                y_line = int(frame.shape[0] * args.trigger_y)
                cv2.line(frame, (0, y_line), (frame.shape[1], y_line), (0,0,255), 2)
                status = 'SENSOR:{} GATE:{} MOTOR:{}'.format(
                    'ON' if sensor_active else 'OFF',
                    'ON' if sensor_gate else 'OFF',
                    'ON' if conveyor.enabled else 'OFF',
                )
                cv2.putText(frame, status, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                cv2.imshow('main_control', frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

    finally:
        conveyor.close(stop=not args.keep_motor_on_exit)
        sensor.close()
        if cap is not None:
            cap.release()
        if not args.no_display:
            cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
