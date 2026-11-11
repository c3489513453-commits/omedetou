param([switch]$NoOpen)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
try {
    $adapter = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.IPv4Address -and $_.NetAdapter.Status -eq 'Up' } | Select-Object -First 1
    if (-not $adapter) { throw 'No active Wi-Fi or Ethernet connection was found.' }
    $address = $adapter.IPv4Address.IPAddress | Select-Object -First 1
    $origin = "http://${address}:4173"
    $node = & (Join-Path $PSScriptRoot 'resolve-node.ps1')
    $python = Join-Path $projectRoot '.venv-admin\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) { throw 'Backend Python environment was not found.' }
    foreach ($port in @(4173, 8766)) {
        $listeners = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
        foreach ($ownerId in ($listeners.OwningProcess | Select-Object -Unique)) {
            $process = Get-CimInstance Win32_Process -Filter "ProcessId=$ownerId"
            if ($process.CommandLine -notmatch 'dev-server|omedetou_admin\.app:create_app') { throw "Port $port is occupied by another program." }
            Stop-Process -Id $ownerId -Force
        }
    }
    $env:OMEDETOU_PUBLIC_ORIGIN = $origin
    $env:OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS = 'http://127.0.0.1:4173,http://localhost:4173'
    Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','omedetou_admin.app:create_app','--factory','--app-dir','src','--host','127.0.0.1','--port','8766') -WorkingDirectory $projectRoot -WindowStyle Hidden
    Start-Process -FilePath $node -ArgumentList @('--input-type=module','-e','"import {createDevServer} from ''./dev-server.mjs''; createDevServer({projectRoot:''..''}).listen(4173,''0.0.0.0'');"') -WorkingDirectory (Join-Path $projectRoot 'frontend') -WindowStyle Hidden
    $ready = $false
    $deadline = (Get-Date).AddSeconds(25)
    do {
        try {
            $page = Invoke-WebRequest -UseBasicParsing -Uri "$origin/frontend/" -TimeoutSec 2
            $backend = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8766/' -TimeoutSec 2
            $ready = $page.StatusCode -eq 200 -and $backend.StatusCode -eq 200
        } catch { }
        if (-not $ready) { Start-Sleep -Milliseconds 500 }
    } while (-not $ready -and (Get-Date) -lt $deadline)
    if (-not $ready) { throw 'Services did not become ready. Please try again.' }
    $url = "$origin/frontend/#/learning"
    Write-Output $url
    if (-not $NoOpen) {
        Start-Process $url
        Add-Type -AssemblyName PresentationFramework
        [System.Windows.MessageBox]::Show("Phone preview ready.`n`nConnect your phone to the same Wi-Fi and open:`n$url`n`nKeep this computer running.", 'Phone preview') | Out-Null
    }
} catch {
    if ($NoOpen) { throw }
    Add-Type -AssemblyName PresentationFramework
    [System.Windows.MessageBox]::Show($_.Exception.Message, 'Phone preview failed') | Out-Null
    exit 1
}
