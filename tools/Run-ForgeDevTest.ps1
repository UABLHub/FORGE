<#
FORGE Dev-box test run: one script, no copy/paste.
Windows PowerShell 5.1 compatible.

Run from any PowerShell window:
    powershell -NoProfile -ExecutionPolicy Bypass -File C:\ACAS\FORGE_A14\tools\Run-ForgeDevTest.ps1

The bypass applies to this one process only; it changes no system settings.

Steps (each must pass before the next):
  0 preflight   Python venv present, git present, Excel not running, repo on the Track A branch
  1 update      git pull --ff-only, print the version
  2 tests       pytest (never starts Excel)
  3 test data   verify and unzip testdata\FORGE_PROD_MIRROR_Run01.zip unless -InputDir is given
  4 build       native Excel build (about 20 minutes)
  5 gate        Excel workflow check on the _PROD.xlsx: privacy on, macros off, parity vs Python
  6 package     one results zip to upload

Everything is logged to <OutDir>\run_log.txt. Upload <OutDir>\FORGE_RESULTS.zip.
#>
param(
    [string]$Repo = "C:\ACAS\FORGE_A14",
    [string]$Py = "C:\ACAS\FORGE_A14_venv\Scripts\python.exe",
    [string]$InputDir = "",
    [string]$ReportsRoot = "C:\ACAS\Reports",
    [int]$ComTimeout = 1800,
    [switch]$SkipTests,
    [switch]$SkipGate
)

$ErrorActionPreference = "Stop"
$ExpectedZipHash = "95c4307f4898dd8e486034cf8322686b0a64cf46a6a8cb058c582dadf930ee0f"

function Write-Step([string]$Text) {
    Write-Host ""
    Write-Host ("==== " + $Text) -ForegroundColor Cyan
}

function Stop-Run([string]$Text) {
    Write-Host ("STOPPED: " + $Text) -ForegroundColor Red
    if ($script:LogStarted) { Stop-Transcript | Out-Null }
    exit 1
}

# Runs a native program, shows and logs its output, and returns its exit code.
# stderr is merged as plain text (PowerShell 5.1 would otherwise turn it into errors).
function Invoke-Native([string]$Exe, [string[]]$ArgList, [string]$LogFile) {
    $prior = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $Exe @ArgList 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $LogFile -Append | Out-Host
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prior
    return $code
}

# ---- 0 preflight
Write-Step "0 preflight"
if (-not (Test-Path $Py -PathType Leaf)) { Stop-Run "Python venv not found: $Py" }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Stop-Run "git is not on PATH" }
if (-not (Test-Path (Join-Path $Repo ".git"))) { Stop-Run "Not a git repo: $Repo" }
$excel = @(Get-Process EXCEL -ErrorAction SilentlyContinue)
if ($excel.Count -gt 0) { Stop-Run "Excel is running ($($excel.Count) process). Save your work, close Excel, run again." }
Set-Location $Repo
$branch = (git branch --show-current).Trim()
if ($branch -ne "track-a/rc87-hardening") { Stop-Run "Repo is on '$branch', expected track-a/rc87-hardening" }
$dirty = @(git status --porcelain)
if ($dirty.Count -gt 0) { $dirty | Out-Host; Stop-Run "Local changes in the repo. Undo them (git restore .) or tell Claude." }
Write-Host "Python: $(& $Py --version)"
Write-Host "PowerShell: $($PSVersionTable.PSVersion)"

# ---- 1 update
Write-Step "1 update"
git pull --ff-only
if ($LASTEXITCODE -ne 0) { Stop-Run "git pull failed" }
$versionLine = (Select-String -Path ".\src\forge_lite.py" -Pattern "^VERSION = " | Select-Object -First 1).Line
$commit = (git log -1 --oneline)
Write-Host "Version: $versionLine"
Write-Host "Commit:  $commit"

$OutDir = Join-Path $ReportsRoot ("RUN_" + (Get-Date -Format "yyyyMMdd_HHmmss"))
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
Start-Transcript -Path (Join-Path $OutDir "run_log.txt") | Out-Null
$script:LogStarted = $true
Write-Host "Output folder: $OutDir"
Write-Host "Version: $versionLine | Commit: $commit"

# ---- 2 tests
if (-not $SkipTests) {
    Write-Step "2 tests (no Excel)"
    $code = Invoke-Native $Py @("-m", "pytest", "-q", "tests/") (Join-Path $OutDir "tests.txt")
    if ($code -ne 0) { Stop-Run "Tests failed (exit $code). Upload $OutDir\tests.txt" }
}

# ---- 3 test data
Write-Step "3 test data"
if ([string]::IsNullOrWhiteSpace($InputDir)) {
    $zip = Join-Path $Repo "testdata\FORGE_PROD_MIRROR_Run01.zip"
    if (-not (Test-Path $zip)) { Stop-Run "Test-data zip missing: $zip" }
    $hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
    if ($hash -ne $ExpectedZipHash) { Stop-Run "Test-data zip checksum mismatch: $hash" }
    $testRoot = "C:\ACAS\TestData\FORGE_PROD_MIRROR"
    Expand-Archive -LiteralPath $zip -DestinationPath $testRoot -Force
    $InputDir = Join-Path $testRoot "Run01_PROD_MIRROR"
}
if (-not (Test-Path $InputDir -PathType Container)) { Stop-Run "Input folder not found: $InputDir" }
$csv = @(Get-ChildItem -LiteralPath $InputDir -File -Recurse | Where-Object { $_.Extension -in ".csv", ".txt" })
Write-Host "Input: $InputDir ($($csv.Count) files)"
if ($csv.Count -eq 0) { Stop-Run "No CSV/TXT files in $InputDir" }

# ---- 4 build
Write-Step "4 native build (about 20 minutes; Excel runs hidden)"
$buildLog = Join-Path $OutDir "build_console.txt"
$code = Invoke-Native $Py @(".\src\forge_lite.py", "--input-dir", $InputDir, "--out-dir", $OutDir, "--run-id", "R01", "--environment", "DEV", "--com-timeout", "$ComTimeout") $buildLog
$gateFile = (Get-ChildItem $OutDir -Filter "*_R01_GATE_RESULT.json" | Select-Object -First 1)
$prodFile = (Get-ChildItem $OutDir -Filter "*_R01_PROD.xlsx" | Select-Object -First 1)
if ($code -ne 0 -or -not $gateFile -or -not $prodFile) {
    $files = @(Get-ChildItem $OutDir -File | Where-Object { $_.Extension -in ".txt", ".json" } | ForEach-Object { $_.FullName })
    if ($files.Count -gt 0) { Compress-Archive -Path $files -DestinationPath (Join-Path $OutDir "FORGE_RESULTS.zip") -Force }
    Stop-Run "Build failed (exit $code). Upload $OutDir\FORGE_RESULTS.zip"
}
$build = Get-Content $gateFile.FullName -Raw | ConvertFrom-Json
$build | Select-Object version, artifact_mode, power_query_live, release_status | Format-List | Out-Host
$build.metrics | Select-Object source_rows, vulnerability_poam, compliance_poam, compliance_baseline_seed_merge_estimate | Format-List | Out-Host
$build.excel_com_full_mode.release_package | Format-List | Out-Host

# ---- 5 gate
$gateCode = 0
if (-not $SkipGate) {
    Write-Step "5 Excel workflow check (about 20-40 minutes)"
    $gateCode = Invoke-Native $Py @(".\tools\dev_workflow_gate.py", "--workbook", $prodFile.FullName, "--expected", $gateFile.FullName) (Join-Path $OutDir "gate_console.txt")
}

# ---- 6 package
Write-Step "6 package results"
Stop-Transcript | Out-Null
$script:LogStarted = $false
$pick = @(Get-ChildItem $OutDir -File | Where-Object {
    $_.Name -like "*workflow_gate.*" -or $_.Name -like "*_GATE_RESULT.json" -or $_.Name -like "*_PROD.xlsx" -or
    $_.Name -in @("build_console.txt", "gate_console.txt", "tests.txt", "run_log.txt") } | ForEach-Object { $_.FullName })
$resultZip = Join-Path $OutDir "FORGE_RESULTS.zip"
Compress-Archive -Path $pick -DestinationPath $resultZip -Force
Write-Host ""
if ($SkipGate) {
    Write-Host "Build finished; gate skipped." -ForegroundColor Yellow
} elseif ($gateCode -eq 0) {
    Write-Host "GATE: PASS" -ForegroundColor Green
} else {
    Write-Host "GATE: FAIL (expected while open items remain; the report says which checks)" -ForegroundColor Yellow
}
Write-Host "Upload this one file: $resultZip" -ForegroundColor Cyan
Invoke-Item $OutDir
