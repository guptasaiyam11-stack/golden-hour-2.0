<#
.SYNOPSIS
  One-click Windows 11 local startup for Golden Hour 2.0 (ZERO cloud cost, NO sam deploy).
  Starts:
    1. Shared FastAPI Backend      -> http://localhost:8000 (Docs: http://localhost:8000/docs)
    2. Website 1: Main Platform    -> http://localhost:5173
    3. Website 2: Hospital Portal  -> http://localhost:5174
  Automatically detects LocalStack (:4566) or DynamoDB Local (:8001) if already started via
  .\scripts\start-local-aws.ps1, and falls back seamlessly to local SQLite otherwise.
#>
param(
    [switch]$OfflineWeather
)
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " GOLDEN HOUR 2.0 - ONE-CLICK LOCAL STARTUP (ZERO AWS CLOUD COST)" -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

foreach ($cmd in @("python", "npm")) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
        Write-Error "Missing required tool: $cmd. Run .\scripts\check-setup.ps1 for details."
        exit 1
    }
}

$BackendDir = Join-Path $RootDir "shared-backend"
$MainDir = Join-Path $RootDir "golden-hour-main"
$HospitalDir = Join-Path $RootDir "golden-hour-hospital"

foreach ($pair in @(
    @((Join-Path $BackendDir ".env.example"), (Join-Path $BackendDir ".env")),
    @((Join-Path $MainDir ".env.example"), (Join-Path $MainDir ".env")),
    @((Join-Path $HospitalDir ".env.example"), (Join-Path $HospitalDir ".env"))
)) {
    if (-not (Test-Path $pair[1])) { Copy-Item $pair[0] $pair[1] }
}

# Auto-detect running local AWS emulators (NEVER touches AWS Cloud!)
$lsUp = Test-NetConnection -ComputerName "127.0.0.1" -Port 4566 -InformationLevel Quiet -WarningAction SilentlyContinue
$ddbUp = Test-NetConnection -ComputerName "127.0.0.1" -Port 8001 -InformationLevel Quiet -WarningAction SilentlyContinue
$awsLocalEnv = ""

if ($lsUp) {
    Write-Host "[AWS LOCAL] LocalStack detected on :4566 — wiring DynamoDB + SNS + EventBridge locally!" -ForegroundColor Green
    $awsLocalEnv = "`$env:LOCALSTACK_ENDPOINT_URL='http://localhost:4566'; `$env:DYNAMODB_ENDPOINT_URL='http://localhost:4566'; `$env:SNS_TOPIC_ARN='arn:aws:sns:ap-south-1:000000000000:golden-hour-alerts-local'; `$env:AWS_ACCESS_KEY_ID='test'; `$env:AWS_SECRET_ACCESS_KEY='test'; `$env:AWS_DEFAULT_REGION='ap-south-1'"
} elseif ($ddbUp) {
    Write-Host "[AWS LOCAL] DynamoDB Local detected on :8001 — connecting Boto3 locally!" -ForegroundColor Green
    $awsLocalEnv = "`$env:DYNAMODB_ENDPOINT_URL='http://localhost:8001'; `$env:AWS_ACCESS_KEY_ID='fakeMyKeyId'; `$env:AWS_SECRET_ACCESS_KEY='fakeSecretAccessKey'; `$env:AWS_DEFAULT_REGION='ap-south-1'"
} else {
    Write-Host "[LOCAL DB]  Using built-in Shared SQLite database (zero setup, 100% offline)." -ForegroundColor Yellow
    Write-Host "            Tip: Run .\scripts\start-local-aws.ps1 first to enable DynamoDB Local or LocalStack." -ForegroundColor DarkGray
}

$weatherFlag = if ($OfflineWeather) { "false" } else { "true" }

Write-Host "[1/3] Starting Shared FastAPI Backend on http://localhost:8000 ..." -ForegroundColor Green
$BackendCmd = @"
cd '$BackendDir'
`$env:APP_MODE='local'
`$env:DEMO_MODE='true'
`$env:DB_BACKEND='auto'
`$env:WEATHER_API_ENABLED='$weatherFlag'
$awsLocalEnv
if (-not (Test-Path '.venv')) {
    python -m venv .venv
    .\.venv\Scripts\pip.exe install -r requirements.txt
}
if (Test-Path '.venv\Scripts\uvicorn.exe') {
    .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
} else {
    python app/standalone_server.py
}
"@
Start-Process powershell -ArgumentList "-NoExit", "-Command", $BackendCmd
Start-Sleep -Seconds 3

Write-Host "[2/3] Starting Website 1 (Main Platform) on http://localhost:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$MainDir'; if (-not (Test-Path 'node_modules')) { npm install }; npm run dev"

Write-Host "[3/3] Starting Website 2 (Hospital Portal) on http://localhost:5174 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$HospitalDir'; if (-not (Test-Path 'node_modules')) { npm install }; npm run dev"

Write-Host ""
Write-Host "Golden Hour 2.0 is launching (ZERO AWS cloud spend):" -ForegroundColor Cyan
Write-Host "  - Main Website    : http://localhost:5173"
Write-Host "  - Hospital Portal : http://localhost:5174"
Write-Host "  - Shared Backend  : http://localhost:8000"
Write-Host "  - Swagger Docs    : http://localhost:8000/docs"
Write-Host "  - Health Check    : http://localhost:8000/api/health"
Write-Host ""
Write-Host "Stop anytime with: .\scripts\stop-all.ps1" -ForegroundColor Yellow
