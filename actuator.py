import socket
import json
import time
import threading


class ActuatorInterface:
    def send(self, cmd: str):
        raise NotImplementedError()


class TCPActuatorClient(ActuatorInterface):
    def __init__(self, host='127.0.0.1', port=6000, timeout=0.5):
        self.host = host
        self.port = port
        self.timeout = timeout

    def send(self, cmd, meta=None):
        """Send either a simple command string or a structured dict.

        If `cmd` is a dict it will be sent as-is. Otherwise a payload
        `{'command': cmd}` is sent; `meta` is attached under 'meta'.
        """
        if isinstance(cmd, dict):
            payload = cmd
        else:
            payload = {'command': cmd}
        if meta is not None:
            payload['meta'] = meta
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(self.timeout)
            s.connect((self.host, self.port))
            s.sendall(json.dumps(payload).encode('utf-8'))
            s.close()
        except Exception as e:
            print('Actuator send failed:', e)


class SimActuator(ActuatorInterface):
    """Simple simulator that logs commands to stdout (and optional file)."""
    def __init__(self, log_file: str = None):
        self.log_file = log_file
        self.lock = threading.Lock()

    def send(self, cmd: str):
        ts = time.time()
        line = f'{ts:.3f} {cmd}'
        with self.lock:
            print('[SimActuator]', line)
            if self.log_file:
                try:
                    with open(self.log_file, 'a') as f:
                        f.write(line + '\n')
                except Exception:
                    pass

