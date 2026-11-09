param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CardArguments
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "未找到项目 Python 环境：$Python。请先完成项目安装。"
}
Push-Location $ProjectRoot
try {
    & $Python -m omedetou_cards.cli @CardArguments
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
