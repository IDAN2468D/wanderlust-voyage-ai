param(
    [switch]$InstallAutoStart
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$WorkerScript = Join-Path $PSScriptRoot "local_worker.py"
$BlenderBin = if ($env:BLENDER_BIN_PATH) { $env:BLENDER_BIN_PATH } else { "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" }

if (-not (Test-Path $BlenderBin)) {
    Write-Warning "Blender executable not found at: $BlenderBin"
    Write-Warning "Set `$env:BLENDER_BIN_PATH to your blender.exe path and re-run."
    exit 1
}

if ($InstallAutoStart) {
    $TaskName = "WanderlustBlenderWorker"
    $Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    $Trigger = New-ScheduledTaskTrigger -AtLogOn
    $Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Description "Auto-starts Wanderlust Blender 5.3 RTX 5060 GPU Worker (port 8095)" -Force | Out-Null
    Write-Host "[OK] Registered Windows Scheduled Task '$TaskName' (auto-starts on logon)." -ForegroundColor Green
}

Write-Host "[INFO] Starting Blender 5.3 GPU Worker on port 8095..." -ForegroundColor Cyan
Write-Host "[INFO] Blender binary: $BlenderBin" -ForegroundColor Gray
Write-Host "[TIP]  To connect Render permanently, expose port 8095 via Tailscale Funnel (tailscale funnel 8095) or Cloudflare Tunnel and set BLENDER_WORKER_URL in Render." -ForegroundColor Yellow

Set-Location $RepoRoot
$env:BLENDER_BIN_PATH = $BlenderBin
python $WorkerScript
