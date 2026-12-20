<#
.SYNOPSIS
  Validates AWS SAM template locally (NO sam deploy, ZERO AWS cloud resources created).
  Works without Docker for `sam validate --lint` and `sam build`.
#>
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not (Get-Command sam -ErrorAction SilentlyContinue)) {
    Write-Error "AWS SAM CLI not installed. Install via: winget install -e --id Amazon.SAM-CLI"
    exit 1
}
Set-Location (Join-Path $RootDir "aws-infrastructure")
Write-Host "[1/2] Validating SAM template (zero cloud deployment)..." -ForegroundColor Green
sam validate --lint
Write-Host "[2/2] Building Lambda packages locally..." -ForegroundColor Green
sam build
Write-Host "`n[PASS] SAM template validated & built locally ($0 cost). Do NOT run sam deploy if staying 100% zero-cost!" -ForegroundColor Cyan
