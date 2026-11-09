param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path,
    [int]$RequiredFreeGB = 25
)

$ErrorActionPreference = 'Stop'
$failures = [System.Collections.Generic.List[string]]::new()

function Find-Python312 {
    $candidates = [System.Collections.Generic.List[string]]::new()
    if ($env:MINERU_PYTHON) {
        $candidates.Add($env:MINERU_PYTHON)
    }

    $projectPython = Join-Path $ProjectRoot 'runtime\python312\python.exe'
    $candidates.Add($projectPython)

    $localPython = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $candidates.Add($localPython)

    foreach ($commandName in @('py.exe', 'python.exe')) {
        $command = Get-Command $commandName -ErrorAction SilentlyContinue
        if ($command) {
            $candidates.Add($command.Source)
        }
    }

    foreach ($candidate in $candidates | Select-Object -Unique) {
        if (-not (Test-Path -LiteralPath $candidate)) {
            continue
        }
        $versionOutput = & $candidate --version 2>&1
        if ($LASTEXITCODE -eq 0 -and $versionOutput -match '^Python (3\.12\.\d+)') {
            return [pscustomobject]@{ Path = $candidate; Version = $Matches[1] }
        }
    }
    return $null
}

$python = Find-Python312
if ($python) {
    Write-Host "Python 3.12 found: $($python.Version) at $($python.Path)"
} else {
    $failures.Add('Python 3.12 not found')
    Write-Host 'Python 3.12 not found'
}

$rootPath = [System.IO.Path]::GetPathRoot((Resolve-Path -LiteralPath $ProjectRoot).Path)
$drive = [System.IO.DriveInfo]::new($rootPath)
$freeGB = [math]::Round($drive.AvailableFreeSpace / 1GB, 1)
Write-Host "Free space on $rootPath $freeGB GB (required: $RequiredFreeGB GB)"
if ($freeGB -lt $RequiredFreeGB) {
    $failures.Add("Insufficient free space on $rootPath")
}

$listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($listener) {
    $failures.Add('127.0.0.1:8000 is already in use')
    Write-Host '127.0.0.1:8000 is already in use'
} else {
    Write-Host '127.0.0.1:8000 available'
}

if ($failures.Count -gt 0) {
    Write-Error ($failures -join '; ')
    exit 1
}

Write-Host 'Preflight passed'
