# RDK X5 BPU Conversion Package

This package contains the project-specific artifacts prepared for converting the custom YOLOv8 seal-sorting model to an RDK X5 BPU model.

## Current Status

Prepared:

- `seal_yolov8n_best.onnx`
  - Exported from `runs/detect/train2/weights/best.pt`
  - Input: `images`, shape `[1, 3, 640, 640]`, float32
  - Output: `output0`, shape `[1, 7, 8400]`
  - Class count: 3
- `classes.txt`
  - `semi-finished product`
  - `brown`
  - `black`
- `calibration_images/`
  - 50 calibration images copied from the training/validation dataset.
- `calibration_list.txt`
  - Relative paths to calibration images.

Verified on RDK X5 board with ONNX Runtime CPU:

```text
inputs [('images', [1, 3, 640, 640], 'tensor(float)')]
outputs [('output0', [1, 7, 8400], 'tensor(float)')]
raw shape (1, 7, 8400)
```

## Important Environment Note

The RDK X5 board currently has BPU runtime packages:

- `hobot_dnn`
- `hrt_model_exec`

But it does not have the model conversion/compiler tools:

- `hb_mapper`
- `horizon_tc_ui`
- `hmct`
- `hbdk4`

The current Windows PC also has no Docker or WSL Linux environment. Therefore, the final `.bin`/`.hbm` BPU model cannot be compiled in the currently available environment.

Use an x86 Linux OpenExplore/D-Robotics model conversion environment for the final BPU compilation step.

## Expected Conversion Flow

1. Enter the official RDK X5/OpenExplore conversion environment.
2. Copy this whole `bpu_conversion` directory into the conversion environment.
3. Run the official YOLOv8 conversion pipeline for RDK X5, using:

```text
seal_yolov8n_best.onnx
calibration_images/
classes.txt
```

4. Generate the RDK X5 BPU runtime model, usually a `.bin` or `.hbm` file depending on the OpenExplore/toolchain version.
5. Copy the generated model back to the board.
6. Validate with the board runtime tool:

```bash
hrt_model_exec model_info --model_file <generated_model>
hrt_model_exec perf --model_file <generated_model>
```

## Post-Conversion Integration Plan

After the BPU model is generated:

1. Add `bpu_detector.py`.
2. Load the BPU model with `hobot_dnn`.
3. Keep output format compatible with the existing control pipeline:

```text
(x1, y1, x2, y2, score, cls)
```

4. Reuse existing code:

- camera: `camera_rdk_mipi.py`
- tracking and trigger logic: `main_control.py`
- class list: `dataset/labels/classes.txt`
- actuator path: `actuator.py`

## Why This Is Needed

The custom ONNX model works on the board but is slow on CPU:

```text
ONNX Runtime CPU: about 2267 ms/frame
```

BPU conversion is required for smooth realtime sorting.
