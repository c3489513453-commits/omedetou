param([string]$BaseUrl = 'http://127.0.0.1:8765')
$ErrorActionPreference = 'Stop'
$health = Invoke-RestMethod -Uri "$($BaseUrl.TrimEnd('/'))/health" -TimeoutSec 10
if ($health.status -ne 'ok') { throw '工作流服务健康检查失败' }
Write-Output '工作流服务正常；Dify HTTP 节点使用：http://workflow_api:8765'
