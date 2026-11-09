$ErrorActionPreference = "Stop"

$targets = @(
    @{ Port = 8766; CommandPattern = "omedetou_admin.app:create_app" },
    @{ Port = 4173; CommandPattern = "dev-server.mjs" }
)

$stopped = @()
$skipped = @()

foreach ($target in $targets) {
    $listeners = Get-NetTCPConnection -LocalPort $target.Port -State Listen -ErrorAction SilentlyContinue

    foreach ($listener in $listeners) {
        $processId = $listener.OwningProcess
        $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
        $commandLine = if ($processInfo) { [string]$processInfo.CommandLine } else { "" }

        if ($commandLine -like "*$($target.CommandPattern)*") {
            Stop-Process -Id $processId -Force -ErrorAction Stop
            $stopped += "$($target.Port) (PID $processId)"
        }
        else {
            $skipped += "$($target.Port) (unrecognized process)"
        }
    }
}

Add-Type -AssemblyName PresentationFramework

if ($skipped.Count -gt 0) {
    $message = "Some ports were not stopped because they did not belong to Omedetou:`n$($skipped -join "`n")"
    [System.Windows.MessageBox]::Show($message, "Omedetou stop check") | Out-Null
    exit 1
}

if ($stopped.Count -eq 0) {
    [System.Windows.MessageBox]::Show("Omedetou is not running.", "Omedetou") | Out-Null
    exit 0
}

$message = "Omedetou services stopped:`n$($stopped -join "`n")`n`nYou can now close the browser tabs."
[System.Windows.MessageBox]::Show($message, "Omedetou stopped") | Out-Null
