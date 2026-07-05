import os
import subprocess
import time


class DigitalInput:
    """Configurable digital input for sensors such as E3Z-D62.

    Backends:
      - disabled: always inactive
      - sim: software pulse generator for dry-run tests
      - file: read 0/1 from a file
      - sysfs: read Linux /sys/class/gpio/gpioN/value
      - gpiod: read a libgpiod line by chip/offset

    The class intentionally keeps hardware assumptions outside main_control.py.
    E3Z-D62 output wiring depends on NPN/PNP type and voltage, so route it
    through level conversion or an external controller before connecting it to
    an RDK X5 GPIO input.
    """

    def __init__(
        self,
        backend="disabled",
        pin=None,
        chip="gpiochip0",
        active_low=False,
        debounce=0.03,
        file_path=None,
        sim_period=2.0,
        sim_active_time=0.25,
    ):
        self.backend = backend
        self.pin = None if pin is None else int(pin)
        self.chip = chip
        self.active_low = bool(active_low)
        self.debounce = float(debounce)
        self.file_path = file_path
        self.sim_period = float(sim_period)
        self.sim_active_time = float(sim_active_time)
        self._last_raw = False
        self._stable = False
        self._last_change = time.time()
        self._start = time.time()
        self._gpiod_line = None

        if self.backend == "sysfs" and self.pin is not None:
            self._setup_sysfs_input(self.pin)
        elif self.backend == "gpiod" and self.pin is not None:
            self._setup_gpiod_input()

    def close(self):
        if self._gpiod_line is not None:
            try:
                self._gpiod_line.release()
            except Exception:
                pass

    def is_active(self):
        raw = self._read_raw()
        if self.active_low:
            raw = not raw

        now = time.time()
        if raw != self._last_raw:
            self._last_raw = raw
            self._last_change = now

        if now - self._last_change >= self.debounce:
            self._stable = raw
        return self._stable

    def _read_raw(self):
        if self.backend == "disabled":
            return False
        if self.backend == "sim":
            t = (time.time() - self._start) % max(self.sim_period, 0.001)
            return t < self.sim_active_time
        if self.backend == "file":
            return self._read_file_value(self.file_path)
        if self.backend == "sysfs":
            return self._read_file_value(f"/sys/class/gpio/gpio{self.pin}/value")
        if self.backend == "gpiod":
            if self._gpiod_line is None:
                return False
            return bool(self._gpiod_line.get_value())
        raise ValueError(f"Unsupported digital input backend: {self.backend}")

    @staticmethod
    def _read_file_value(path):
        if not path:
            return False
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read().strip() in ("1", "true", "True", "HIGH", "high")
        except OSError:
            return False

    @staticmethod
    def _setup_sysfs_input(pin):
        gpio_dir = f"/sys/class/gpio/gpio{pin}"
        if not os.path.isdir(gpio_dir):
            try:
                with open("/sys/class/gpio/export", "w", encoding="utf-8") as f:
                    f.write(str(pin))
            except OSError:
                pass
            time.sleep(0.05)
        try:
            with open(f"{gpio_dir}/direction", "w", encoding="utf-8") as f:
                f.write("in")
        except OSError:
            pass

    def _setup_gpiod_input(self):
        try:
            import gpiod
        except ImportError as exc:
            raise RuntimeError("gpiod backend requires python3-libgpiod/gpiod") from exc

        chip = gpiod.Chip(self.chip)
        self._gpiod_line = chip.get_line(self.pin)
        self._gpiod_line.request(consumer="seal-sorter-sensor", type=gpiod.LINE_REQ_DIR_IN)


class DigitalOutput:
    """Configurable output for motor enable or relay-style controls."""

    def __init__(
        self,
        backend="disabled",
        pin=None,
        chip="gpiochip0",
        active_low=False,
        file_path=None,
        on_command=None,
        off_command=None,
    ):
        self.backend = backend
        self.pin = None if pin is None else int(pin)
        self.chip = chip
        self.active_low = bool(active_low)
        self.file_path = file_path
        self.on_command = on_command
        self.off_command = off_command
        self._state = False
        self._gpiod_line = None

        if self.backend == "sysfs" and self.pin is not None:
            self._setup_sysfs_output(self.pin)
        elif self.backend == "gpiod" and self.pin is not None:
            self._setup_gpiod_output()

    def close(self, reset=True):
        if reset:
            self.set(False)
        if self._gpiod_line is not None:
            try:
                self._gpiod_line.release()
            except Exception:
                pass

    def set(self, enabled):
        enabled = bool(enabled)
        self._state = enabled
        raw = not enabled if self.active_low else enabled

        if self.backend == "disabled":
            return
        if self.backend == "sim":
            print(f"[DigitalOutput:sim] set={int(enabled)}")
            return
        if self.backend == "file":
            self._write_file_value(self.file_path, raw)
            return
        if self.backend == "sysfs":
            self._write_file_value(f"/sys/class/gpio/gpio{self.pin}/value", raw)
            return
        if self.backend == "gpiod":
            if self._gpiod_line is not None:
                self._gpiod_line.set_value(1 if raw else 0)
            return
        if self.backend == "command":
            cmd = self.on_command if enabled else self.off_command
            if cmd:
                subprocess.run(cmd, shell=True, check=False)
            return
        raise ValueError(f"Unsupported digital output backend: {self.backend}")

    @staticmethod
    def _write_file_value(path, value):
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("1" if value else "0")
        except OSError as exc:
            print(f"Digital output write failed ({path}): {exc}")

    @staticmethod
    def _setup_sysfs_output(pin):
        gpio_dir = f"/sys/class/gpio/gpio{pin}"
        if not os.path.isdir(gpio_dir):
            try:
                with open("/sys/class/gpio/export", "w", encoding="utf-8") as f:
                    f.write(str(pin))
            except OSError:
                pass
            time.sleep(0.05)
        try:
            with open(f"{gpio_dir}/direction", "w", encoding="utf-8") as f:
                f.write("out")
        except OSError:
            pass

    def _setup_gpiod_output(self):
        try:
            import gpiod
        except ImportError as exc:
            raise RuntimeError("gpiod backend requires python3-libgpiod/gpiod") from exc

        chip = gpiod.Chip(self.chip)
        self._gpiod_line = chip.get_line(self.pin)
        default = 1 if self.active_low else 0
        self._gpiod_line.request(
            consumer="seal-sorter-motor",
            type=gpiod.LINE_REQ_DIR_OUT,
            default_vals=[default],
        )


class ConveyorMotor:
    """Motor enable wrapper.

    The DC gear motor must be driven by a motor driver or speed controller.
    This class only controls an enable/relay/PWM-controller input line.
    """

    def __init__(self, output=None, auto_start=False):
        self.output = output or DigitalOutput()
        self.enabled = False
        if auto_start:
            self.start()

    def start(self):
        self.output.set(True)
        self.enabled = True

    def stop(self):
        self.output.set(False)
        self.enabled = False

    def close(self, stop=True):
        if stop:
            self.stop()
        self.output.close(reset=stop)
