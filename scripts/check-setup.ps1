<#
.SYNOPSIS
  Checks all local prerequisites on Windows 11 for Golden Hour 2.0 (Zero-Cost Local Mode).
  Verifies Python, Node.js, npm, Java, AWS CLI, AWS SAM CLI, Docker/Finch, Boto3, and local ports.
#>
$ErrorActionPreference = "Continue"
Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " GOLDEN HOUR 2.0 - WINDOWS 11 LOCAL ENVIRONMENT CHECK ($0 COST)" -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

function Check-Tool($Label, $Cmd, $ArgsList, $Required) {
    $found = Get-Command $Cmd -ErrorAction SilentlyContinue
    if (-not $found -and $Cmd -eq "aws" -and (Test-Path "C:\Program Files\Amazon\AWSCLIV2\aws.exe")) {
        $found = "C:\Program Files\Amazon\AWSCLIV2\aws.exe"
    }
    if ($found) {
        try {
            $ver = (& $found $ArgsList 2>&1 | Select-Object -First 1)
            Write-Host "  [PASS] $($Label.PadRight(22)) : $ver" -ForegroundColor Green
        } catch {
            Write-Host "  [PASS] $($Label.PadRight(22)) : Found ($found)" -ForegroundColor Green
        }
    } else {
        if ($Required) {
            Write-Host "  [FAIL] $($Label.PadRight(22)) : NOT FOUND (Required)" -ForegroundColor Red
        } else {
            Write-Host "  [OPT ] $($Label.PadRight(22)) : Not installed (Optional — fallback supported)" -ForegroundColor Yellow
        }
    }
}

Write-Host "`n1. Core & Local AWS Tools:" -ForegroundColor White
Check-Tool "Python 3.12"     "python" "--version" $true
Check-Tool "Node.js LTS"     "node"   "--version" $true
Check-Tool "npm"             "npm"    "--version" $true
Check-Tool "Java (DynamoDB)" "java"   "-version"  $false
Check-Tool "AWS CLI v2"      "aws"    "--version" $false
Check-Tool "AWS SAM CLI"     "sam"    "--version" $false
Check-Tool "Docker Desktop"  "docker" "--version" $false
Check-Tool "AWS Finch"       "finch"  "--version" $false

Write-Host "`n2. Python Packages:" -ForegroundColor White
foreach ($pkg in @("boto3", "fastapi", "uvicorn", "pydantic", "requests", "cedarpy")) {
    $ok = python -c "import $pkg" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [PASS] Python '$pkg' installed" -ForegroundColor Green
    } else {
        $tag = if ($pkg -in @("boto3", "cedarpy")) { "[OPT ]" } else { "[INFO]" }
        $clr = if ($pkg -in @("boto3", "cedarpy")) { "Yellow" } else { "Cyan" }
        Write-Host "  $tag Python '$pkg' not in global env (start-all.ps1 installs into shared-backend\.venv)" -ForegroundColor $clr
    }
}

Write-Host "`n3. Local Service Ports:" -ForegroundColor White
$ports = @(
    @{Port=8000; Name="Shared FastAPI Backend"},
    @{Port=5173; Name="Website 1 (Main Platform)"},
    @{Port=5174; Name="Website 2 (Hospital Portal)"},
    @{Port=8001; Name="DynamoDB Local (Optional)"},
    @{Port=4566; Name="LocalStack Emulator (Optional)"}
)
foreach ($p in $ports) {
    $up = Test-NetConnection -ComputerName "127.0.0.1" -Port $p.Port -InformationLevel Quiet -WarningAction SilentlyContinue
    if ($up) {
        Write-Host "  [OPEN] Port $($p.Port) ($($p.Name)) is listening" -ForegroundColor Green
    } else {
        Write-Host "  [IDLE] Port $($p.Port) ($($p.Name)) is free" -ForegroundColor DarkGray
    }
}

Write-Host "`nCheck complete. Run .\scripts\start-all.ps1 to launch backend + both websites!" -ForegroundColor Cyan
