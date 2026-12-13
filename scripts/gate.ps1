# Pre-merge check (task A9): unit tests + smoke runs on a few fixed train files.
# Prints ĐẠT / KHÔNG ĐẠT; exit code 0 only on ĐẠT.
# usage: powershell -ExecutionPolicy Bypass -File scripts\gate.ps1 [-Seconds 10] [-Files 0,4,11]
param([int]$Seconds = 10, [int[]]$Files = @(0, 4, 11))
$Repo = Split-Path -Parent $PSScriptRoot
Set-Location $Repo
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$py = Join-Path $Repo ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "No .venv: run scripts\setup.ps1 first"; exit 2 }

$results = @()

Write-Host "== 1. Unit tests (pytest) =="
& $py -m pytest python\tests -q
$results += [pscustomobject]@{ Step = "pytest"; Ok = ($LASTEXITCODE -eq 0); Detail = "" }

Write-Host "== 2. Smoke runs ($Seconds s each) =="
foreach ($f in $Files) {
    $out = & $py -m leastwa smoke $f --seconds $Seconds
    $ok = ($LASTEXITCODE -eq 0)
    $line = $out | Select-Object -First 1
    $detail = ""
    try {
        $j = $line | ConvertFrom-Json
        $detail = "n=$($j.n) valid=$($j.valid) len=$($j.strip_length) min_gap=$($j.min_gap) check=$($j.check_s)s wall=$($j.wall_s)s"
    } catch { $detail = "$out" }
    $results += [pscustomobject]@{ Step = ("smoke set_{0:D6}" -f $f); Ok = $ok; Detail = $detail }
}

Write-Host ""
$results | Format-Table -AutoSize | Out-String -Width 200 | Write-Host
if (($results | Where-Object { -not $_.Ok }).Count -eq 0) {
    Write-Host "ĐẠT" -ForegroundColor Green; exit 0
} else {
    Write-Host "KHÔNG ĐẠT" -ForegroundColor Red; exit 1
}
