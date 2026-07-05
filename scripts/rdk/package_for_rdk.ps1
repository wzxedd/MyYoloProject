$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$outDir = Join-Path $root "dist"
$outFile = Join-Path $outDir "MyYoloProject_rdk.tar.gz"

New-Item -ItemType Directory -Force -Path $outDir | Out-Null

Push-Location $root
try {
    if (Test-Path $outFile) {
        Remove-Item -LiteralPath $outFile -Force
    }

    $items = @(
        "actuator.py",
        "camera_mipi.py",
        "camera_rdk_mipi.py",
        "check_deps.py",
        "data.yaml",
        "infer_camera.py",
        "main_control.py",
        "README.md",
        "requirements.txt",
        "robot_mapper.py",
        "robot_simulator.py",
        "ros_bridge.py",
        "rdk_deploy",
        "utils",
        "scripts",
        "dataset/labels/classes.txt",
        "runs/detect/train-3/weights/mifengq_best_rdkx5.bin",
        "yolov8n.onnx",
        "RDKX5_YOLOV8_SEAL_SORTING_DEV_MANUAL.md"
    )

    tar -czf $outFile @items
    Write-Host "Created $outFile"
}
finally {
    Pop-Location
}
