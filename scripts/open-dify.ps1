$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'service-launcher-ui.ps1')
$difyUrl = 'http://localhost/apps'
$composeRoot = Join-Path $projectRoot '.worktrees\dify-local\runtime\dify\docker'

function Test-DifyReady {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $difyUrl -TimeoutSec 2
        return $response.StatusCode -eq 200
    } catch { return $false }
}

function Test-DockerReady {
    try {
        & $dockerPath info --format '{{.ServerVersion}}' 2>$null | Out-Null
        return $LASTEXITCODE -eq 0
    } catch { return $false }
}

$mutex = New-Object System.Threading.Mutex($false, 'Local\OmedetouDifyLauncher')
$locked = $false
try {
    $locked = $mutex.WaitOne(0)
    if (-not $locked) { exit 0 }
    if (-not (Test-DifyReady)) {
        Show-ServiceStartup '打开 Dify' '正在启动 Dify；若需下载依赖，可能需要几分钟，请等待自动打开。'
        if (-not (Test-Path -LiteralPath (Join-Path $composeRoot 'docker-compose.yaml'))) {
            throw '未找到现有 Dify 安装目录，请检查本地安装位置。'
        }
        $dockerPath = 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
        if (-not (Test-Path -LiteralPath $dockerPath)) { throw '未找到 Docker Desktop。' }
        if (-not (Test-DockerReady)) {
            Update-ServiceStartup '正在启动 Docker 服务；随后会继续启动 Dify，请不要重复点击…'
            Start-Process -FilePath 'C:\Program Files\Docker\Docker\Docker Desktop.exe' -WindowStyle Hidden
            $deadline = (Get-Date).AddMinutes(3)
            do {
                Update-ServiceStartup '正在等待 Docker 就绪…'
                Start-Sleep -Seconds 3
                $dockerReady = Test-DockerReady
                if ((Get-Date) -gt $deadline) { throw 'Docker 启动超时，请打开 Docker Desktop 检查状态。' }
            } while (-not $dockerReady)
        }
        $logRoot = Join-Path $projectRoot '.tmp\service-launchers'
        New-Item -ItemType Directory -Path $logRoot -Force | Out-Null
        $started = $false
        for ($attempt = 1; $attempt -le 3; $attempt++) {
            Update-ServiceStartup "正在准备 Dify 依赖并启动服务（第 $attempt 次尝试）。下载期间请保持网络连接…"
            $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
            $process = Start-Process -FilePath $dockerPath -ArgumentList @('compose','--parallel','1','up','-d') -WorkingDirectory $composeRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logRoot "dify-$stamp.log") -RedirectStandardError (Join-Path $logRoot "dify-$stamp-error.log") -PassThru
            # Retain the native handle before polling: Windows PowerShell 5 may
            # otherwise lose ExitCode for a redirected child after Refresh().
            $null = $process.Handle
            while (-not $process.HasExited) {
                Update-ServiceStartup '正在下载缺失依赖或启动 Dify，完成后自动打开网页；请勿重复点击。'
                Start-Sleep -Milliseconds 500
                $process.Refresh()
            }
            $process.WaitForExit()
            if ($process.ExitCode -eq 0 -or (Test-DifyReady)) { $started = $true; break }
        }
        if (-not $started) { throw "Dify 依赖下载或启动失败。请检查网络后重试。详细日志：$logRoot" }
        $deadline = (Get-Date).AddMinutes(3)
        while (-not (Test-DifyReady)) {
            Update-ServiceStartup 'Dify 容器已启动，正在等待网页就绪…'
            if ((Get-Date) -gt $deadline) { throw 'Dify 正在启动但尚未就绪，请稍后重试。' }
            Start-Sleep -Seconds 2
        }
    }
    Close-ServiceStartup
    Start-Process $difyUrl
} catch {
    Close-ServiceStartup
    [System.Windows.Forms.MessageBox]::Show($_.Exception.Message, '打开 Dify') | Out-Null
    exit 1
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
