param(
    [switch]$InstallAutoStart,
    [switch]$Restart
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
    $RegPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
    $Cmd = "powershell.exe -NoProfile -WindowStyle Minimized -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    Set-ItemProperty -Path $RegPath -Name "WanderlustBlenderWorker" -Value $Cmd
    Write-Host "[OK] Auto-start enabled in Windows Startup (HKCU Run) - no Admin required." -ForegroundColor Green
}

$Existing = Get-NetTCPConnection -LocalPort 8095 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($Existing) {
    if ($Restart) {
        Write-Host "[INFO] Stopping existing worker on port 8095 (PID $($Existing.OwningProcess))..." -ForegroundColor Yellow
        Stop-Process -Id $Existing.OwningProcess -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 1
    } else {
        Write-Host "[OK] Blender 5.3 GPU Worker is already running on port 8095 (PID $($Existing.OwningProcess))." -ForegroundColor Green
        Write-Host "[TIP] Run with -Restart to reload it, or expose port 8095 via Tailscale Funnel / Cloudflare Tunnel for Render." -ForegroundColor Yellow
        exit 0
    }
}

Write-Host "[INFO] Starting Blender 5.3 GPU Worker on port 8095..." -ForegroundColor Cyan
Write-Host "[INFO] Blender binary: $BlenderBin" -ForegroundColor Gray

Set-Location $RepoRoot
$env:BLENDER_BIN_PATH = $BlenderBin
python $WorkerScript
