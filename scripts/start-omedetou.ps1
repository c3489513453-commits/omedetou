$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$backendPython = Join-Path $projectRoot ".venv-admin\Scripts\python.exe"
$frontendRoot = Join-Path $projectRoot "frontend"
$backendUrl = "http://127.0.0.1:8766/"
$frontendReadyUrl = "http://127.0.0.1:4173/frontend/"
$frontendPreviewUrl = "http://127.0.0.1:4173/frontend/device-preview.html"

function Test-LocalPage {
    param([string]$Url)

    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 2
        return $response.StatusCode -ge 200 -and $response.StatusCode -lt 500
    }
    catch {
        return $false
    }
}

if (-not (Test-Path -LiteralPath $backendPython)) {
    Add-Type -AssemblyName PresentationFramework
    [System.Windows.MessageBox]::Show("Backend environment was not found.`n$backendPython", "Startup failed") | Out-Null
    exit 1
}

if (-not (Test-LocalPage -Url $backendUrl)) {
    # This launcher always opens the loopback preview, even when phone access
    # uses a separately configured public origin.
    $desktopLearningOrigin = ([Uri]$frontendReadyUrl).GetLeftPart([System.UriPartial]::Authority)
    $extraLearningOrigins = @($env:OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    $env:OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS = (($extraLearningOrigins + $desktopLearningOrigin | Select-Object -Unique) -join ',')
    Start-Process `
        -FilePath $backendPython `
        -ArgumentList @(
            "-m", "uvicorn", "omedetou_admin.app:create_app", "--factory",
            "--app-dir", "src", "--host", "127.0.0.1", "--port", "8766"
        ) `
        -WorkingDirectory $projectRoot `
        -WindowStyle Hidden
}

if (-not (Test-LocalPage -Url $frontendReadyUrl)) {
    $nodeResolver = Join-Path $PSScriptRoot "resolve-node.ps1"
    try {
        $nodeExecutable = & $nodeResolver
    }
    catch {
        Add-Type -AssemblyName PresentationFramework
        [System.Windows.MessageBox]::Show("Node.js was not found. The frontend cannot start.", "Startup failed") | Out-Null
        exit 1
    }

    Start-Process `
        -FilePath $nodeExecutable `
        -ArgumentList @("dev-server.mjs") `
        -WorkingDirectory $frontendRoot `
        -WindowStyle Hidden
}

$deadline = (Get-Date).AddSeconds(20)
do {
    $backendReady = Test-LocalPage -Url $backendUrl
    $frontendReady = Test-LocalPage -Url $frontendReadyUrl
    if ($backendReady -and $frontendReady) {
        break
    }
    Start-Sleep -Milliseconds 500
} while ((Get-Date) -lt $deadline)

if (-not $backendReady -or -not $frontendReady) {
    Add-Type -AssemblyName PresentationFramework
    $message = "Startup timed out.`nBackend: $backendReady`nFrontend: $frontendReady"
    [System.Windows.MessageBox]::Show($message, "Startup incomplete") | Out-Null
    exit 1
}

Start-Process $backendUrl
Start-Process $frontendPreviewUrl
