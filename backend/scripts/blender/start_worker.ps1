param(
    [switch]$InstallAutoStart,
    [switch]$Restart,
    [switch]$Background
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

$PythonW = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $PythonW) {
    $PyExe = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
    if ($PyExe) {
        $Candidate = Join-Path (Split-Path $PyExe -Parent) "pythonw.exe"
        if (Test-Path $Candidate) { $PythonW = $Candidate }
    }
}

if ($InstallAutoStart) {
    $RegPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
    if ($PythonW) {
        $Cmd = "`"$PythonW`" `"$WorkerScript`""
    } else {
        $Cmd = "powershell.exe -NoProfile -WindowStyle Minimized -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    }
    Set-ItemProperty -Path $RegPath -Name "WanderlustBlenderWorker" -Value $Cmd
    Write-Host "[OK] Auto-start enabled in Windows Startup (HKCU Run, windowless pythonw) - no Admin required." -ForegroundColor Green
}

$Existing = Get-NetTCPConnection -LocalPort 8095 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($Existing) {
    if ($Restart) {
        Write-Host "[INFO] Stopping existing worker on port 8095 (PID $($Existing.OwningProcess))..." -ForegroundColor Yellow
        Stop-Process -Id $Existing.OwningProcess -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 1
    } else {
        Write-Host "[OK] Blender 5.3 GPU Worker is already running on port 8095 (PID $($Existing.OwningProcess))." -ForegroundColor Green
        Write-Host "[TIP] Run with -Restart to reload it, or -Background to run windowless via pythonw.exe." -ForegroundColor Yellow
        exit 0
    }
}

Set-Location $RepoRoot
$env:BLENDER_BIN_PATH = $BlenderBin

if ($Background -and $PythonW) {
    Start-Process -FilePath $PythonW -ArgumentList "`"$WorkerScript`"" -WorkingDirectory $RepoRoot
    Write-Host "[OK] Blender 5.3 GPU Worker started silently in background via pythonw.exe (port 8095)." -ForegroundColor Green
    Write-Host "[INFO] Logs: backend\data\tour_videos\worker.log" -ForegroundColor Gray
    exit 0
}

Write-Host "[INFO] Starting Blender 5.3 GPU Worker on port 8095..." -ForegroundColor Cyan
Write-Host "[INFO] Blender binary: $BlenderBin" -ForegroundColor Gray
python $WorkerScript
