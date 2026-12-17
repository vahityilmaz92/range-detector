$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$venv = Join-Path $PSScriptRoot '.venv'
$python = Join-Path $venv 'Scripts\python.exe'

function Test-Venv {
    param([string]$Exe)
    if (-not (Test-Path -LiteralPath $Exe)) { return $false }
    try {
        & $Exe -c "import sys, streamlit, plotly, pandas" 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

if (-not (Test-Venv $python)) {
    if (Test-Path -LiteralPath $venv) {
        Write-Host '.venv calismiyor (baska bilgisayardan kopyalanmis olabilir); silinip yeniden kuruluyor...'
        Remove-Item -LiteralPath $venv -Recurse -Force
    }

    $base = $null
    foreach ($ver in @('3.14', '3.13', '3.12')) {
        try {
            & py "-$ver" --version 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) { $base = $ver; break }
        } catch { }
    }
    if (-not $base) {
        throw 'Python 3.12 veya ustu kurun (tercihen 3.14): https://www.python.org/downloads/windows/ - py baslaticisi gerekli.'
    }

    Write-Host "Sanal ortam kuruluyor: Python $base"
    & py "-$base" -m venv .venv
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $python)) { throw 'Sanal ortam olusturulamadi.' }
    & $python -m pip install -q --upgrade pip
    & $python -m pip install -q -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Bagimliliklar kurulamadi.' }
    if (-not (Test-Venv $python)) { throw 'Kurulan sanal ortam dogrulanamadi.' }
}

$port = if ($env:RANGE_DETECTOR_PORT) { $env:RANGE_DETECTOR_PORT } else { '8501' }
Write-Host "Panel: http://127.0.0.1:$port"
& $python run.py
