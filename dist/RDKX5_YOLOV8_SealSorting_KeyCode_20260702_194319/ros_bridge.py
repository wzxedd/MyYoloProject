"""
Simple bridge: try to publish detections to ROS if rospy available,
otherwise send JSON over TCP to localhost:5000 as fallback.
"""
import socket
import json
try:
    import rospy
    from std_msgs.msg import String
    ROS_AVAILABLE = True
except Exception:
    ROS_AVAILABLE = False

def send_tcp(payload, host='127.0.0.1', port=5000):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect((host, port))
        s.sendall(json.dumps(payload).encode('utf-8'))
    except Exception as e:
        print('TCP send failed', e)
    finally:
        s.close()

class DetectionBridge:
    def __init__(self):
        if ROS_AVAILABLE:
            rospy.init_node('detection_bridge', anonymous=True)
            self.pub = rospy.Publisher('/detections', String, queue_size=1)
        else:
            # placeholder for any initialization required for TCP fallback
            pass

    def publish(self, dets):
        payload = {'detections': [{'x1':d[0],'y1':d[1],'x2':d[2],'y2':d[3],'score':d[4],'cls':d[5]} for d in dets]}
        if ROS_AVAILABLE:
            self.pub.publish(json.dumps(payload))
        else:
            send_tcp(payload)

    def publish_robot_cmd(self, cmd_payload):
        """Publish structured robot command (dict)."""
        if ROS_AVAILABLE:
            # reuse same publisher for simplicity (stringified JSON)
            try:
                self.pub.publish(json.dumps({'robot_command': cmd_payload}))
            except Exception:
                pass
        else:
            send_tcp({'robot_command': cmd_payload}, host='127.0.0.1', port=5001)
