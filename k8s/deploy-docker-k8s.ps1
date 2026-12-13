#requires -Version 5.1
<#
.SYNOPSIS
    Builds the Wanderlust Voyage AI backend image and deploys the full backend stack
    (PostgreSQL, Elasticsearch 8.15, FastAPI Backend, Telegram Bot Polling Worker)
    to Docker Desktop Kubernetes (docker-desktop context).
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$K8sDir = Join-Path $RepoRoot "k8s"
$BackendDir = Join-Path $RepoRoot "backend"
$Namespace = "wanderlust"
$Context = "docker-desktop"
$ImageTag = "wanderlust-backend:local"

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

Write-Host "=== 3. Building local backend image ($ImageTag) ===" -ForegroundColor Cyan
Push-Location $RepoRoot
try {
    docker build -t $ImageTag $BackendDir
    if ($LASTEXITCODE -ne 0) {
        throw "Docker build failed for $ImageTag."
    }

    Write-Host "=== 4. Applying Kubernetes manifests from $K8sDir ===" -ForegroundColor Cyan
    kubectl apply -f $K8sDir
    if ($LASTEXITCODE -ne 0) {
        throw "kubectl apply failed."
    }
}
finally {
    Pop-Location
}

Write-Host "=== 5. Waiting for rollouts in namespace '$Namespace' ===" -ForegroundColor Cyan
$deployments = @("postgres", "wanderlust-backend", "wanderlust-telegram-bot")
foreach ($dep in $deployments) {
    Write-Host "Waiting for deployment/$dep ..." -ForegroundColor Yellow
    kubectl rollout status "deployment/$dep" -n $Namespace --timeout=180s
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Rollout for deployment/$dep did not complete within 180s. Check 'kubectl describe pod -n $Namespace'."
        exit 1
    }
}

Write-Host "=== 6. Cluster resources in namespace '$Namespace' ===" -ForegroundColor Cyan
kubectl get pods,svc -n $Namespace

Write-Host ""
Write-Host "Deployment complete! Backend API should be reachable at: http://localhost:8001/health" -ForegroundColor Green
Write-Host "Note: Elasticsearch may take ~30s to become Ready; check with 'kubectl get pods -n $Namespace'." -ForegroundColor DarkGray
