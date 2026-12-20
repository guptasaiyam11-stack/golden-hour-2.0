<#
.SYNOPSIS
  Starts local open-source AWS services independently at $0 cloud cost.
  Mode 1 (Default): DynamoDB Local on http://localhost:8001 (uses local Java JAR or Docker/Finch).
  Mode 2 (-Mode localstack): LocalStack Hobby on http://localhost:4566 (DynamoDB + SNS + EventBridge + S3).
  NEVER runs sam deploy or touches AWS Cloud.
#>
param(
    [ValidateSet("dynamodb", "localstack")]
    [string]$Mode = "dynamodb",
    [string]$DynamoLocalDir = "D:\AWS-Tools\DynamoDBLocal",
    [int]$DynamoPort = 8001
)
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$ComposeFile = Join-Path $RootDir "aws-infrastructure\docker-compose.local-aws.yml"

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " GOLDEN HOUR 2.0 - LOCAL AWS SERVICES LAUNCHER (ZERO CLOUD COST)" -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

if ($Mode -eq "dynamodb") {
    $up = Test-NetConnection -ComputerName "127.0.0.1" -Port $DynamoPort -InformationLevel Quiet -WarningAction SilentlyContinue
    if (-not $up) {
        if (Test-Path (Join-Path $DynamoLocalDir "DynamoDBLocal.jar")) {
            Write-Host "[1/2] Starting Java DynamoDB Local on http://localhost:$DynamoPort (No Docker needed)..." -ForegroundColor Green
            $cmd = "cd '$DynamoLocalDir'; java `"-Djava.library.path=./DynamoDBLocal_lib`" -jar DynamoDBLocal.jar -sharedDb -port $DynamoPort -dbPath ./data"
            Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmd
            Start-Sleep -Seconds 3
        } elseif (Get-Command docker -ErrorAction SilentlyContinue) {
            Write-Host "[1/2] Starting DynamoDB Local container via Docker on http://localhost:$DynamoPort ..." -ForegroundColor Green
            docker compose -f $ComposeFile up -d dynamodb-local
            Start-Sleep -Seconds 3
        } elseif (Get-Command finch -ErrorAction SilentlyContinue) {
            Write-Host "[1/2] Starting DynamoDB Local container via AWS Finch on http://localhost:$DynamoPort ..." -ForegroundColor Green
            finch compose -f $ComposeFile up -d dynamodb-local
            Start-Sleep -Seconds 3
        } else {
            Write-Error "Neither DynamoDBLocal.jar (in $DynamoLocalDir), Docker, nor Finch was found. See documentation/AWS_LOCAL_TOOLS_GUIDE.md."
            exit 1
        }
    } else {
        Write-Host "[1/2] DynamoDB Local is already running on http://localhost:$DynamoPort." -ForegroundColor Green
    }

    Write-Host "[2/2] Creating & seeding all 9 tables in DynamoDB Local (dummy local credentials)..." -ForegroundColor Green
    $env:AWS_ACCESS_KEY_ID = "fakeMyKeyId"
    $env:AWS_SECRET_ACCESS_KEY = "fakeSecretAccessKey"
    $env:AWS_DEFAULT_REGION = "ap-south-1"
    python (Join-Path $RootDir "shared-backend\database\init_dynamodb_local.py") --endpoint "http://localhost:$DynamoPort" --region "ap-south-1"
    Write-Host "`n[READY] DynamoDB Local ready! Now run .\scripts\start-all.ps1" -ForegroundColor Cyan
}
elseif ($Mode -eq "localstack") {
    $runtime = if (Get-Command docker -ErrorAction SilentlyContinue) { "docker" } elseif (Get-Command finch -ErrorAction SilentlyContinue) { "finch" } else { $null }
    if (-not $runtime) {
        Write-Error "LocalStack requires Docker Desktop or AWS Finch. Use '-Mode dynamodb' for zero-container Java DynamoDB Local!"
        exit 1
    }
    if (-not $env:LOCALSTACK_AUTH_TOKEN) {
        Write-Host "[NOTE] LocalStack 2026 images require a free Hobby auth token (`$env:LOCALSTACK_AUTH_TOKEN`)." -ForegroundColor Yellow
        Write-Host "       If startup prompts for a token, create a free Hobby account (no credit card) at https://app.localstack.cloud/ or use '-Mode dynamodb'." -ForegroundColor Yellow
    }
    Write-Host "[1/2] Starting LocalStack on http://localhost:4566 via $runtime ..." -ForegroundColor Green
    & $runtime compose -f $ComposeFile --profile localstack up -d
    Start-Sleep -Seconds 5

    Write-Host "[2/2] Initializing DynamoDB tables + SNS Topic + EventBridge Rule + S3 Bucket in LocalStack..." -ForegroundColor Green
    $env:AWS_ACCESS_KEY_ID = "test"
    $env:AWS_SECRET_ACCESS_KEY = "test"
    $env:AWS_DEFAULT_REGION = "ap-south-1"
    python (Join-Path $RootDir "shared-backend\database\init_localstack_services.py") --endpoint "http://localhost:4566" --region "ap-south-1"
    Write-Host "`n[READY] LocalStack ready! Now run .\scripts\start-all.ps1" -ForegroundColor Cyan
}
