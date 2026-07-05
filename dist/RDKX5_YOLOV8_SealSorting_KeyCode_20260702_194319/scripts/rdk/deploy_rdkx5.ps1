param(
    [string]$BoardIp = "",
    [string]$BoardUser = "root",
    [int]$BoardPort = 22,
    [string]$BoardHome = "/home/root"
)

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$sourceBin = Join-Path $root "runs\detect\train-3\weights\mifengq_best_rdkx5.bin"
$sourceList = Join-Path $root "rdk_deploy\custom.list"
$sourceConfig = Join-Path $root "rdk_deploy\custom_workconfig.json"
$sourceReadme = Join-Path $root "rdk_deploy\README.md"
$sourceLauncher = Join-Path $root "rdk_deploy\run_realtime_camera_bin.sh"

if (-not (Test-Path -LiteralPath $sourceBin)) {
    throw "Model file not found: $sourceBin"
}

$stageRoot = Join-Path $root "dist\rdkx5_deploy"
$stageConfig = Join-Path $stageRoot "config"
New-Item -ItemType Directory -Force -Path $stageConfig | Out-Null

Copy-Item -LiteralPath $sourceBin -Destination (Join-Path $stageConfig "mifengq_best_rdkx5.bin") -Force
Copy-Item -LiteralPath $sourceList -Destination (Join-Path $stageConfig "custom.list") -Force
Copy-Item -LiteralPath $sourceConfig -Destination (Join-Path $stageConfig "custom_workconfig.json") -Force
Copy-Item -LiteralPath $sourceReadme -Destination (Join-Path $stageRoot "README.md") -Force
Copy-Item -LiteralPath $sourceLauncher -Destination (Join-Path $stageRoot "run_realtime_camera_bin.sh") -Force

Write-Host "Staged RDK X5 deploy bundle at: $stageRoot"
Write-Host "  - config/mifengq_best_rdkx5.bin"
Write-Host "  - config/custom.list"
Write-Host "  - config/custom_workconfig.json"

if ($BoardIp) {
    $remoteConfig = "$BoardHome/hobot_ws/config"
    $remoteUserHost = "$BoardUser@$BoardIp"

    ssh -p $BoardPort $remoteUserHost "mkdir -p '$remoteConfig'"
    scp -P $BoardPort (Join-Path $stageConfig "mifengq_best_rdkx5.bin") "$remoteUserHost`:$remoteConfig/mifengq_best_rdkx5.bin"
    scp -P $BoardPort (Join-Path $stageConfig "custom.list") "$remoteUserHost`:$remoteConfig/custom.list"
    scp -P $BoardPort (Join-Path $stageConfig "custom_workconfig.json") "$remoteUserHost`:$remoteConfig/custom_workconfig.json"
    scp -P $BoardPort (Join-Path $stageRoot "run_realtime_camera_bin.sh") "$remoteUserHost`:$BoardHome/hobot_ws/run_realtime_camera_bin.sh"
    ssh -p $BoardPort $remoteUserHost "chmod +x '$BoardHome/hobot_ws/run_realtime_camera_bin.sh'"
    Write-Host "Copied files to ${remoteUserHost}:$remoteConfig"
}
