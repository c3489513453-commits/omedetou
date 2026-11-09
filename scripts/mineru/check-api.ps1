param(
    [string]$HostAddress = '127.0.0.1',
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'
$baseUrl = "http://$HostAddress`:$Port"

try {
    $health = Invoke-WebRequest -UseBasicParsing -TimeoutSec 15 -Uri "$baseUrl/v1/health"
    if ($health.StatusCode -ne 200) {
        throw "Health endpoint returned HTTP $($health.StatusCode)"
    }

    $docs = Invoke-WebRequest -UseBasicParsing -TimeoutSec 15 -Uri "$baseUrl/docs"
    if ($docs.StatusCode -ne 200) {
        throw "API documentation returned HTTP $($docs.StatusCode)"
    }
} catch {
    Write-Error "MinerU API check failed at $baseUrl`: $($_.Exception.Message)"
    exit 1
}

Write-Host "MinerU API healthy: $baseUrl/v1/health"
Write-Host "MinerU API docs available: $baseUrl/docs"
