$ErrorActionPreference = "Stop"

$nodeCommand = Get-Command node -ErrorAction SilentlyContinue
if ($nodeCommand -and (Test-Path -LiteralPath $nodeCommand.Source)) {
    Write-Output $nodeCommand.Source
    return
}

$candidates = @()
if ($env:ProgramFiles) {
    $candidates += Join-Path $env:ProgramFiles "nodejs\node.exe"
}
if ($env:LOCALAPPDATA) {
    $candidates += Join-Path $env:LOCALAPPDATA "Programs\nodejs\node.exe"
}
if ($env:USERPROFILE) {
    $candidates += Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
}

foreach ($candidate in $candidates) {
    if ($candidate -and (Test-Path -LiteralPath $candidate)) {
        Write-Output $candidate
        return
    }
}

throw "Node.js executable was not found."
