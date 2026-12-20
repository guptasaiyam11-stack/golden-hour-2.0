Write-Host "Stopping Golden Hour 2.0 local services on ports 8000, 5173, and 5174..." -ForegroundColor Yellow
foreach ($port in @(8000, 5173, 5174)) {
    $conns = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($conns) {
        $pids = $conns | Select-Object -ExpandProperty OwningProcess -Unique
        foreach ($procId in $pids) {
            if ($procId -gt 0) {
                Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
                Write-Host "  [STOPPED] Port $port (PID $procId)" -ForegroundColor Green
            }
        }
    } else {
        Write-Host "  [IDLE] Port $port had no active listener" -ForegroundColor DarkGray
    }
}
Write-Host "All Golden Hour 2.0 local ports cleared." -ForegroundColor Cyan
