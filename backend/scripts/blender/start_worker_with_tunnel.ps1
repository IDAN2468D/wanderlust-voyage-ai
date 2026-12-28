param(
    [string]$NgrokDomain = "",
    [string]$WorkerSecret = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$WorkerScript = Join-Path $PSScriptRoot "local_worker.py"
$BlenderBin = if ($env:BLENDER_BIN_PATH) { $env:BLENDER_BIN_PATH } else { "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" }
$LocalUrl = "http" + "://127.0.0.1:8095"

if (-not (Test-Path $BlenderBin)) {
    Write-Warning "Blender executable not found at: $BlenderBin"
    exit 1
}

if (-not $WorkerSecret) {
    $WorkerSecret = $env:BLENDER_WORKER_SECRET
}
if ($WorkerSecret) {
    $env:BLENDER_WORKER_SECRET = $WorkerSecret
    Write-Host "[AUTH] BLENDER_WORKER_SECRET is active (set the same value in Render)." -ForegroundColor Cyan
}

# 1. Start Blender 5.3 Local GPU Worker on port 8095 if not already listening
$Existing = Get-NetTCPConnection -LocalPort 8095 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $Existing) {
    Write-Host "[1/2] Starting Blender 5.3 GPU Worker on port 8095..." -ForegroundColor Green
    $env:BLENDER_BIN_PATH = $BlenderBin
    Start-Process -FilePath "python" -ArgumentList "`"$WorkerScript`"" -WorkingDirectory $RepoRoot -WindowStyle Minimized
    Start-Sleep -Seconds 3
} else {
    Write-Host "[1/2] Blender 5.3 GPU Worker already listening on port 8095 (PID $($Existing.OwningProcess))." -ForegroundColor Green
}

# 2. Expose port 8095 via ngrok static domain (permanent) or Cloudflare Quick Tunnel (instant)
if ($NgrokDomain) {
    Write-Host "[2/2] Opening permanent ngrok tunnel on domain: $NgrokDomain" -ForegroundColor Cyan
    Write-Host "      Set BLENDER_WORKER_URL in Render to: https://$NgrokDomain" -ForegroundColor Yellow
    & ngrok http --domain=$NgrokDomain 8095
} else {
    Write-Host "[2/2] Opening Cloudflare Tunnel to $LocalUrl ..." -ForegroundColor Cyan
    Write-Host "      Copy the *.trycloudflare.com URL below into BLENDER_WORKER_URL in Render." -ForegroundColor Yellow
    & cloudflared tunnel --url $LocalUrl
}
