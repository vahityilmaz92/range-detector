$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    try { & py -3.14 --version | Out-Host }
    catch { throw 'Python 3.14 kurun: https://www.python.org/downloads/windows/' }
    & py -3.14 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Sanal ortam oluşturulamadı.' }
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Bağımlılıklar kurulamadı.' }
}

Write-Host 'Panel: http://127.0.0.1:8501'
& $python run.py
