# Daliuren Bifa rule library -- one-shot self check (Windows PowerShell 5.1+ / pwsh 7+)
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File setup.ps1                # install deps + tests + gates
#   powershell -ExecutionPolicy Bypass -File setup.ps1 -SkipInstall   # deps already present
#   powershell -ExecutionPolicy Bypass -File setup.ps1 -Books "D:\books"
#
# Exit code: 0 = all green; 1 = tests or gates failed.
# NOTE: keep this file ASCII-only -- Windows PowerShell 5.1 reads .ps1 as ANSI
#       when there is no BOM, which corrupts non-ASCII string literals.

param(
    [switch]$SkipInstall,
    [string]$Books = ""
)

$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $Root
$failed = 0

function Get-PythonExe {
    foreach ($cand in @("python", "python3", "py")) {
        $cmd = Get-Command $cand -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        $ver = & $cmd.Source -c "import sys;print('%d.%d'%sys.version_info[:2])" 2>$null
        if (-not $ver) { continue }
        if (([version]$ver) -ge [version]"3.10") { return $cmd.Source }
    }
    throw "Python >= 3.10 not found in PATH"
}

$py = Get-PythonExe
$pyver = & $py -c "import sys;print(sys.version.split()[0])"
Write-Host "== Python: $py ($pyver)"

if ($Books) {
    $env:DLR_BOOKS = (Resolve-Path $Books).Path
}
$bookDir = $env:DLR_BOOKS
if (-not $bookDir) {
    # default: <repo>\..\gu-ji (written via code points to stay ASCII-only)
    $guJi = ([string][char]0x53E4) + ([string][char]0x7C4D)
    $bookDir = Join-Path (Split-Path -Parent $Root) $guJi
}
Write-Host "== Books dir: $bookDir"

if (-not $SkipInstall) {
    if (Test-Path (Join-Path $Root "requirements.txt")) {
        Write-Host "== Installing dependencies"
        & $py -m pip install -r (Join-Path $Root "requirements.txt") --quiet
        if ($LASTEXITCODE -ne 0) { Write-Warning "pip install failed; continuing (use -SkipInstall to silence)" }
    }
}

Write-Host "== Unit tests (unittest discover)"
& $py -m unittest discover -s tests -t . -q
if ($LASTEXITCODE -ne 0) { $failed = 1 }

Write-Host "== Regression gates"
& $py tools\gates.py
if ($LASTEXITCODE -ne 0) { $failed = 1 }

Pop-Location
if ($failed) { Write-Host "== RESULT: FAIL"; exit 1 }
Write-Host "== RESULT: PASS"
exit 0
