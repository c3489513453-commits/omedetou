$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$launcher = Join-Path $root 'scripts\workflow\start-api.ps1'
$envFile = Join-Path $root 'infra\workflow\env.example'

if (-not (Test-Path -LiteralPath $launcher)) { throw 'launcher missing' }
if (-not (Test-Path -LiteralPath $envFile)) { throw 'env example missing' }

$json = & $launcher -Check | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'launcher check failed' }
if ($json.host -ne '127.0.0.1') { throw 'direct host service must stay local-only' }
if ($json.port -lt 1024) { throw 'port must be configurable and non-privileged' }
if ($json.app -ne 'omedetou_cards.api:app') { throw 'wrong ASGI app' }
if (-not $json.result_root) { throw 'result root missing' }

$compose = Join-Path $root 'infra\workflow\docker-compose.yaml'
if (-not (Test-Path -LiteralPath $compose)) { throw 'private Docker service definition missing' }

$docker = 'C:\Users\LENOVO\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe'
$difyCompose = Join-Path $root 'runtime\dify\docker\docker-compose.yaml'
$difyOverride = Join-Path $root 'runtime\dify\docker\docker-compose.override.yaml'
if ((Test-Path -LiteralPath $docker) -and (Test-Path -LiteralPath $difyCompose)) {
    $resolved = (& $docker compose -f $difyCompose -f $difyOverride -f $compose config --format json) | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0) { throw 'combined Dify/workflow compose paths are invalid' }
    if (-not (Test-Path -LiteralPath $resolved.services.workflow_api.build.context)) { throw 'workflow build context resolves outside the project' }
    $resolvedDockerfile = Join-Path $resolved.services.workflow_api.build.context $resolved.services.workflow_api.build.dockerfile
    if (-not (Test-Path -LiteralPath $resolvedDockerfile)) { throw 'workflow Dockerfile does not resolve from combined build context' }
}

Write-Output 'workflow startup contract passed'
