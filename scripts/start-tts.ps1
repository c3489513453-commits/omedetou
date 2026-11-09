$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'service-launcher-ui.ps1')
$projectRoot = Split-Path -Parent $PSScriptRoot
$engineRoot = Join-Path (Split-Path -Parent $projectRoot) 'AivisSpeech-Engine\Windows-x64'
$enginePath = Join-Path $engineRoot 'run.exe'
$ttsUrl = 'http://127.0.0.1:10101'
$logRoot = Join-Path $projectRoot '.tmp\service-launchers'
function Test-TtsReady {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri "$ttsUrl/version" -TimeoutSec 2
        return $response.StatusCode -eq 200
    } catch { return $false }
}
$mutex = New-Object System.Threading.Mutex($false, 'Local\OmedetouTtsLauncher')
$locked = $false
try {
    $locked = $mutex.WaitOne(0)
    if (-not $locked) { exit 0 }
    if (-not (Test-TtsReady)) {
        if (-not (Test-Path -LiteralPath $enginePath)) { throw "未找到 TTS 引擎：$enginePath" }
        Show-ServiceStartup '启动 TTS' '正在启动语音合成服务，加载模型需要一些时间…'
        New-Item -ItemType Directory -Path $logRoot -Force | Out-Null
        $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
        $existing = Get-CimInstance Win32_Process -Filter "Name='run.exe'" | Where-Object { $_.ExecutablePath -eq $enginePath -and ($_.CommandLine -notmatch '--port\s+\d+' -or $_.CommandLine -match '--port\s+10101(?:\s|$)') } | Select-Object -First 1
        if ($existing) {
            $process = Get-Process -Id $existing.ProcessId
        } else {
            # Older launches from the desktop app may have used its redirected cache.
            # Reuse installed model files, without deleting or overwriting either copy.
            $modelRoot = Join-Path ([Environment]::GetFolderPath('ApplicationData')) 'AivisSpeech-Engine\Models'
            New-Item -ItemType Directory -Path $modelRoot -Force | Out-Null
            $packagesRoot = Join-Path $env:LOCALAPPDATA 'Packages'
            Get-ChildItem -LiteralPath $packagesRoot -Directory -Filter 'OpenAI.Codex_*' -ErrorAction SilentlyContinue | ForEach-Object {
                $cachedModels = Join-Path $_.FullName 'LocalCache\Roaming\AivisSpeech-Engine\Models'
                if (Test-Path -LiteralPath $cachedModels) {
                    Get-ChildItem -LiteralPath $cachedModels -File -Filter '*.aivmx' | ForEach-Object {
                        $destination = Join-Path $modelRoot $_.Name
                        if (-not (Test-Path -LiteralPath $destination)) {
                            Update-ServiceStartup '正在准备已有声音模型，无需重复下载，请稍候…'
                            Copy-Item -LiteralPath $_.FullName -Destination $destination
                        }
                    }
                }
                $cachedBert = Join-Path $_.FullName 'LocalCache\Roaming\AivisSpeech-Engine\BertModelCaches'
                $targetBert = Join-Path ([Environment]::GetFolderPath('ApplicationData')) 'AivisSpeech-Engine\BertModelCaches'
                if (Test-Path -LiteralPath $cachedBert) {
                    Get-ChildItem -LiteralPath $cachedBert -File -Recurse | Where-Object { $_.Length -gt 0 -and $_.Name -notmatch '\.(lock|incomplete)$' } | ForEach-Object {
                        $relative = $_.FullName.Substring($cachedBert.Length).TrimStart('\')
                        $destination = Join-Path $targetBert $relative
                        if (-not (Test-Path -LiteralPath $destination)) {
                            Update-ServiceStartup '正在复用已有语言模型缓存，请稍候…'
                            New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
                            Copy-Item -LiteralPath $_.FullName -Destination $destination
                        }
                    }
                }
            }
            $process = Start-Process -FilePath $enginePath -ArgumentList @('--host','127.0.0.1','--port','10101','--output_log_utf8','--disable_sentry') -WorkingDirectory $engineRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logRoot "tts-$stamp.log") -RedirectStandardError (Join-Path $logRoot "tts-$stamp-error.log") -PassThru
        }
        $deadline = (Get-Date).AddMinutes(10)
        while (-not (Test-TtsReady)) {
            $process.Refresh()
            if ($process.HasExited) { throw "TTS 启动失败，请检查日志：$logRoot" }
            if ((Get-Date) -gt $deadline) { throw "TTS 启动尚未完成，请稍后重试。日志：$logRoot" }
            Update-ServiceStartup '正在加载或下载声音模型，首次启动可能需要数分钟；完成后自动打开管理接口…'
            Start-Sleep -Milliseconds 500
        }
    }
    Close-ServiceStartup
    Start-Process "$ttsUrl/docs"
} catch {
    Close-ServiceStartup
    [System.Windows.Forms.MessageBox]::Show($_.Exception.Message, '启动 TTS 失败') | Out-Null
    exit 1
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
