<#
.SYNOPSIS
  Stops local AWS container services (LocalStack / DynamoDB Local) cleanly.
#>
$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$ComposeFile = Join-Path $RootDir "aws-infrastructure\docker-compose.local-aws.yml"

Write-Host "Stopping local AWS emulation services..." -ForegroundColor Yellow
if (Get-Command docker -ErrorAction SilentlyContinue) {
    docker compose -f $ComposeFile --profile localstack down 2>$null
} elseif (Get-Command finch -ErrorAction SilentlyContinue) {
    finch compose -f $ComposeFile --profile localstack down 2>$null
}
foreach ($port in @(8001, 4566)) {
    $conns = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($conns) {
        foreach ($procId in ($conns | Select-Object -ExpandProperty OwningProcess -Unique)) {
            if ($procId -gt 0) {
                Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
                Write-Host "  [STOPPED] Port $port (PID $procId)" -ForegroundColor Green
            }
        }
    }
}
Write-Host "Local AWS emulation ports (8001, 4566) stopped." -ForegroundColor Cyan
