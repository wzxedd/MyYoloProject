"""Simple TCP robot simulator that accepts JSON commands and replies with ACK.

Listens on given host/port and prints received commands. Useful for end-to-end testing.
"""
import socket
import threading
import json
import time


class RobotSimulator:
    def __init__(self, host='0.0.0.0', port=6000):
        self.host = host
        self.port = port
        self._sock = None
        self._running = False

    def start(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(4)
        self._running = True
        print(f'RobotSimulator listening on {self.host}:{self.port}')
        try:
            while self._running:
                conn, addr = self._sock.accept()
                threading.Thread(target=self._handle_conn, args=(conn, addr), daemon=True).start()
        except KeyboardInterrupt:
            pass
        finally:
            self._sock.close()

    def _handle_conn(self, conn, addr):
        with conn:
            try:
                data = b''
                while True:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    data += chunk
                text = data.decode('utf-8')
                try:
                    payload = json.loads(text)
                except Exception:
                    payload = {'raw': text}
                ts = time.time()
                print(f'[RobotSim] {ts:.3f} from {addr}:', payload)
                # simulate action time
                time.sleep(0.2)
                resp = {'status': 'ok', 'received': payload}
                conn.sendall(json.dumps(resp).encode('utf-8'))
            except Exception as e:
                print('RobotSim connection handler error:', e)


def run_server(host='0.0.0.0', port=6000):
    sim = RobotSimulator(host=host, port=port)
    sim.start()


if __name__ == '__main__':
    run_server()
