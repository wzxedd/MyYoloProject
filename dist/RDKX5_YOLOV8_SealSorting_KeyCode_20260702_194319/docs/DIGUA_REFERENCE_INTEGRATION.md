# digua Reference Integration Notes

This project was improved by referencing the desktop `digua/endservice`
project structure. The useful parts were integrated as maintainable RDK X5
service patterns; device-locking and authorization code from `digua` was not
copied.

## Reused Ideas

- One-command service startup for camera preview and detection.
- Background process management with PID files and log files.
- Port cleanup before restarting the camera service.
- Simple service status and log inspection commands.
- Browser-based camera window for operation and debugging.

## Not Copied

- USB authorization-dog checks.
- Fixed SD card CID and SoC UID binding.
- Encrypted `.so`/binary startup wrappers.
- ROS2 depth-camera code unrelated to the MIPI IMX219 sealing-ring sorter.
- YOLOv11 OBB grasping logic, because this project uses YOLOv8-style sealing
  ring detection and sorting.

## RDK X5 cam2 Parameters

The current hardware uses the cam2 MIPI path with an IMX219 sensor. Runtime
tests showed that the stable preview/detection settings are:

```bash
MIPI_PIPE_ID=1
MIPI_CHANNEL=2
MIPI_SENSOR_WIDTH=1920
MIPI_SENSOR_HEIGHT=1080
MIPI_WIDTH=640
MIPI_HEIGHT=480
```

`MIPI_CHANNEL=0` can return a buffer whose size does not match `640x480`, which
causes distorted or garbled preview. `MIPI_CHANNEL=2` returns the expected
`640 * 480 * 3 / 2` NV12 frame buffer.

## Service Usage On Board

From the board project directory:

```bash
cd /userdata/rdkstudio/projects/studio-default-project/MyYoloProject
chmod +x scripts/rdk/rdk_camera_service.sh
```

Start pure camera preview:

```bash
scripts/rdk/rdk_camera_service.sh preview
```

Start realtime detection preview:

```bash
scripts/rdk/rdk_camera_service.sh detect
```

Check status:

```bash
scripts/rdk/rdk_camera_service.sh status
```

View logs:

```bash
scripts/rdk/rdk_camera_service.sh logs
```

Stop service:

```bash
scripts/rdk/rdk_camera_service.sh stop
```

Open the browser page from the PC:

```text
http://192.168.128.10:8080/
```
