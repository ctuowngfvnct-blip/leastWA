# One-time (and re-runnable) setup on Windows:
#   build the solver, create .venv with the Python package, run a smoke test.
# usage: powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 [-NoNative] [-SkipSmoke]
param([switch]$NoNative, [switch]$SkipSmoke)
$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
Set-Location $Repo

function Fail($msg) { Write-Host "SETUP FAILED: $msg" -ForegroundColor Red; exit 1 }

# --- Rust ------------------------------------------------------------------
$cargoBin = Join-Path $env:USERPROFILE ".cargo\bin"
if (-not (Get-Command cargo -ErrorAction SilentlyContinue) -and (Test-Path (Join-Path $cargoBin "cargo.exe"))) {
    $env:PATH = "$cargoBin;$env:PATH"   # rustup installed but not on PATH
}
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    Fail "cargo not found. Install Rust from https://rustup.rs (needs 1.90+), then re-run."
}
$rv = (& rustc --version) -replace '^rustc (\d+)\.(\d+).*', '$1.$2'
$maj, $min = $rv.Split('.') | ForEach-Object { [int]$_ }
if ($maj -lt 1 -or ($maj -eq 1 -and $min -lt 90)) { Fail "rustc $rv is too old, run: rustup update" }
Write-Host "rustc $rv OK"

if (-not $NoNative) { $env:RUSTFLAGS = "-C target-cpu=native" }
Write-Host "Building solver (first build takes a few minutes)..."
& cargo build --release --features only_final_svg
if ($LASTEXITCODE -ne 0) { Fail "cargo build failed" }
$exe = Join-Path $Repo "target\release\nesting-solver.exe"
if (-not (Test-Path $exe)) { Fail "binary not found at $exe" }

# --- Python ----------------------------------------------------------------
$venvPy = Join-Path $Repo ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    if (Get-Command py -ErrorAction SilentlyContinue) { & py -3 -m venv .venv }
    elseif (Get-Command python -ErrorAction SilentlyContinue) { & python -m venv .venv }
    else { Fail "Python 3.11+ not found. Install it from https://www.python.org" }
    if ($LASTEXITCODE -ne 0) { Fail "could not create .venv" }
}
& $venvPy -m pip install --quiet --disable-pip-version-check -r requirements.txt
if ($LASTEXITCODE -ne 0) { Fail "pip install -r requirements.txt failed" }
& $venvPy -m pip install --quiet --disable-pip-version-check -e python
if ($LASTEXITCODE -ne 0) { Fail "pip install -e python failed" }
Write-Host "Python environment OK (.venv)"

# --- smoke test ------------------------------------------------------------
if (-not $SkipSmoke) {
    & $venvPy -m leastwa smoke 0 --seconds 10
    if ($LASTEXITCODE -ne 0) {
        Fail "smoke test failed (training data expected in ..\data\ITHackathon\train, or set LEASTWA_DATA)"
    }
}
Write-Host "SETUP OK" -ForegroundColor Green
