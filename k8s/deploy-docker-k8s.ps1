#requires -Version 5.1
<#
.SYNOPSIS
    Builds the Wanderlust Voyage AI backend & frontend images and deploys the full stack
    (PostgreSQL, Elasticsearch 8.15, FastAPI Backend, Telegram Bot Polling Worker, Next.js Frontend)
    to Docker Desktop Kubernetes (docker-desktop context).
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$K8sDir = Join-Path $RepoRoot "k8s"
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"
$Namespace = "wanderlust"
$Context = "docker-desktop"
$BackendImageTag = "wanderlust-backend:local"
$FrontendImageTag = "wanderlust-frontend:local"

function Assert-Tool {
    param([string]$Name)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required tool '$Name' was not found on PATH. Please install Docker Desktop with Kubernetes enabled."
    }
}

Write-Host "=== 1. Verifying Docker and kubectl ===" -ForegroundColor Cyan
Assert-Tool -Name "docker"
Assert-Tool -Name "kubectl"

docker info --format "Docker Engine: {{.ServerVersion}}"
if ($LASTEXITCODE -ne 0) {
    throw "Docker daemon is not running. Start Docker Desktop and try again."
}

Write-Host "=== 2. Switching kubectl context to '$Context' ===" -ForegroundColor Cyan
kubectl config use-context $Context
if ($LASTEXITCODE -ne 0) {
    throw "Failed to switch kubectl context to '$Context'. Ensure Kubernetes is enabled in Docker Desktop."
}

Write-Host "=== 3. Building local images ($BackendImageTag & $FrontendImageTag) ===" -ForegroundColor Cyan
Push-Location $RepoRoot
try {
    docker build -t $BackendImageTag $BackendDir
    if ($LASTEXITCODE -ne 0) {
        throw "Docker build failed for $BackendImageTag."
    }

    docker build --build-arg NEXT_PUBLIC_API_URL=http://localhost:8001 -t $FrontendImageTag $FrontendDir
    if ($LASTEXITCODE -ne 0) {
        throw "Docker build failed for $FrontendImageTag."
    }

    # Docker Desktop Kubernetes (containerd/kind) keeps its own image store; import rebuilt :local images
    cmd /c "docker exec desktop-control-plane true >nul 2>nul"
    if ($LASTEXITCODE -eq 0) {
        Write-Host "=== 3b. Loading rebuilt :local images into desktop-control-plane containerd store ===" -ForegroundColor Cyan
        foreach ($img in @($BackendImageTag, $FrontendImageTag)) {
            $tmpName = ($img -replace "[:/]", "_") + ".tar"
            $hostTar = Join-Path $env:TEMP $tmpName
            docker save -o $hostTar $img
            if ($LASTEXITCODE -ne 0) { throw "docker save failed for $img." }
            cmd /c "docker exec -i desktop-control-plane ctr -n k8s.io images import - < `"$hostTar`""
            if ($LASTEXITCODE -ne 0) { throw "ctr image import failed for $img." }
            Remove-Item -Force -ErrorAction SilentlyContinue $hostTar
        }
    }

    Write-Host "=== 4. Applying Kubernetes manifests from $K8sDir ===" -ForegroundColor Cyan
    $existingSecret = kubectl get secret wanderlust-secrets -n $Namespace --ignore-not-found -o name 2>$null
    Get-ChildItem -Path $K8sDir -Filter "*.yaml" | Sort-Object Name | ForEach-Object {
        if ($existingSecret -and $_.Name -eq "01-config-and-secrets.yaml") {
            Write-Host "Preserving existing secret/wanderlust-secrets (skipping 01-config-and-secrets.yaml overwrite)." -ForegroundColor DarkGray
            return
        }
        kubectl apply -f $_.FullName
        if ($LASTEXITCODE -ne 0) {
            throw "kubectl apply failed for $($_.Name)."
        }
    }

    Write-Host "=== 5. Restarting app deployments to pick up rebuilt :local images ===" -ForegroundColor Cyan
    kubectl rollout restart deployment/wanderlust-backend deployment/wanderlust-telegram-bot deployment/wanderlust-frontend -n $Namespace
}
finally {
    Pop-Location
}

Write-Host "=== 6. Waiting for rollouts in namespace '$Namespace' ===" -ForegroundColor Cyan
$deployments = @("postgres", "wanderlust-backend", "wanderlust-telegram-bot", "wanderlust-frontend")
foreach ($dep in $deployments) {
    Write-Host "Waiting for deployment/$dep ..." -ForegroundColor Yellow
    kubectl rollout status "deployment/$dep" -n $Namespace --timeout=180s
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Rollout for deployment/$dep did not complete within 180s. Check 'kubectl describe pod -n $Namespace'."
        exit 1
    }
}

Write-Host "=== 7. Cluster resources in namespace '$Namespace' ===" -ForegroundColor Cyan
kubectl get pods,svc -n $Namespace

Write-Host ""
Write-Host "Full stack deployed to Kubernetes!" -ForegroundColor Green
Write-Host "  Frontend UI : http://localhost:3000" -ForegroundColor Green
Write-Host "  Backend API : http://localhost:8001/health" -ForegroundColor Green
Write-Host "  Telegram Bot: deployment/wanderlust-telegram-bot (polling_runner)" -ForegroundColor Green
Write-Host "Note: Elasticsearch may take ~30s to become Ready; check with 'kubectl get pods -n $Namespace'." -ForegroundColor DarkGray
