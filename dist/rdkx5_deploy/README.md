# RDK X5 Direct Deploy Bundle

This bundle is for deploying the converted RDK X5 `.bin` model to the board-side
`hobot_ws` layout.

Expected board layout:

```text
/home/root/hobot_ws/
└── config/
    ├── mifengq_best_rdkx5.bin
    ├── custom.list
    └── custom_workconfig.json
```

After copying the files to the board, validate with the official sample:

```bash
source /opt/tros/humble/setup.bash
cd /home/root/hobot_ws
ros2 run dnn_node_example example --ros-args \
  -p feed_type:=0 \
  -p config_file:=config/custom_workconfig.json \
  -p image:=config/test.jpg \
  -p image_type:=0 \
  -p dump_render_img:=1
```

For live camera input, use the bundled board-side launcher:

```bash
chmod +x /home/root/hobot_ws/run_realtime_camera_bin.sh
/home/root/hobot_ws/run_realtime_camera_bin.sh start
```

The launcher starts the MIPI camera by default and loads:

- `config/mifengq_best_rdkx5.bin`
- `config/custom_workconfig.json`
- `config/custom.list`

If your board uses USB instead of MIPI, run:

```bash
CAMERA_MODE=usb /home/root/hobot_ws/run_realtime_camera_bin.sh start
```
