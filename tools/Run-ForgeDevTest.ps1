<#
FORGE Dev-box test run: one script, no copy/paste.
Windows PowerShell 5.1 compatible (also runs under PowerShell 7).

Run from a normal PowerShell console window (not the ISE):
    powershell -NoProfile -ExecutionPolicy Bypass -File C:\ACAS\FORGE_A14\tools\Run-ForgeDevTest.ps1

The bypass applies to this one process only; it changes no system settings. If a Group Policy
enforces an execution policy, -ExecutionPolicy Bypass is ignored and PowerShell refuses the
script; ask the admin, or run the steps by hand (see docs/STATUS_LATEST.md).

Steps (each must pass before the next):
  0 preflight   Python venv and packages, git, no stray Excel, repo clean on the Track A branch
  1 update      git pull --ff-only (skip with -SkipPull), print the version
  2 tests       pytest (never starts Excel)
  3 test data   verify testdata\SHA256SUMS, then unzip testdata\FORGE_PROD_MIRROR_Run01.zip unless -InputDir is given
  4 build       native Excel build (about 5-10 minutes; A25C refreshed everything in ~2 minutes)
  5 gate        Excel workflow check on the _PROD.xlsx (about 10-15 minutes: identity checks first, then
                T1, T2 and T3 each refresh everything once at ~2-3 minutes, plus recalculation and
                row-by-row parity). On PASS the gate, not the build, replaces the Dev companion.
  6 package     one results zip to upload

Every step logs to <OutDir>. Whatever step stops the run, <OutDir>\FORGE_RESULTS.zip is written:
upload that one file.

Options:
  -SkipPull         do not run git pull (offline Dev box; the repo must already be current)
  -SkipTests        skip pytest
  -SkipGate         build only
  -StopOrphanExcel  end hidden Excel processes left by an earlier automated run (they show
                    /automation on their command line); a normal Excel window is never touched
#>
param(
    [string]$Repo = "C:\ACAS\FORGE_A14",
    [string]$Py = "C:\ACAS\FORGE_A14_venv\Scripts\python.exe",
    [string]$InputDir = "",
    [string]$ReportsRoot = "C:\ACAS\Reports",
    [string]$TestDataRoot = "C:\ACAS\TestData\FORGE_PROD_MIRROR",
    [int]$ComTimeout = 1800,
    [int]$GateTotalBudget = 1800,
    [switch]$SkipPull,
    [switch]$SkipTests,
    [switch]$SkipGate,
    [switch]$StopOrphanExcel
)

$ErrorActionPreference = "Stop"
$ExpectedZipHash = "95c4307f4898dd8e486034cf8322686b0a64cf46a6a8cb058c582dadf930ee0f"
$ExpectedBranch = "track-a/rc87-hardening"

# A trailing backslash on a quoted path ("C:\My Data\") reaches python as C:\My Data" in
# PowerShell 5.1, so strip it from every folder argument.
function Get-CleanPath([string]$PathText) {
    if ([string]::IsNullOrWhiteSpace($PathText)) { return $PathText }
    $t = $PathText.Trim().Trim('"')
    if ($t.Length -gt 3) { $t = $t.TrimEnd('\', '/') }
    return $t
}
$Repo = Get-CleanPath $Repo
$Py = Get-CleanPath $Py
$InputDir = Get-CleanPath $InputDir
$ReportsRoot = Get-CleanPath $ReportsRoot
$TestDataRoot = Get-CleanPath $TestDataRoot

# Python: unbuffered (progress shows as it happens) and UTF-8 on stdout/stderr only (otherwise a
# non-cp1252 character in a print raises UnicodeEncodeError on a pipe). PYTHONUTF8 is NOT set: it
# would change how the generator reads files that have no explicit encoding.
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONIOENCODING = "utf-8"
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false) } catch { }

$script:LogStarted = $false
$script:OutDir = $null
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Write-Step([string]$Text) {
    Write-Host ""
    Write-Host ("==== " + $Text + "   [" + (Get-Date -Format "HH:mm:ss") + "]") -ForegroundColor Cyan
}

function Stop-Log {
    if ($script:LogStarted) {
        try { Stop-Transcript | Out-Null } catch { }
        $script:LogStarted = $false
    }
}

# Writes <OutDir>\FORGE_RESULTS.zip from every result file in OutDir. Uses .NET directly and opens
# each file with sharing, so a file still held open (the transcript, a log) does not stop it.
# Compress-Archive in 5.1 fails on such files and would end the run with no zip at all.
function Save-Results {
    if (-not $script:OutDir -or -not (Test-Path -LiteralPath $script:OutDir)) { return $null }
    Stop-Log
    $zipPath = Join-Path $script:OutDir "FORGE_RESULTS.zip"
    $patterns = @("*.txt", "*.json", "*.md", "*.log", "*_PROD.xlsx", "*_PYTHON_REFERENCE.xlsx")
    $files = @(Get-ChildItem -LiteralPath $script:OutDir -File | Where-Object {
        $n = $_.Name
        ($n -ne "FORGE_RESULTS.zip") -and ($n -notlike "*_WORKFLOW_TEST.xlsx") -and
        (@($patterns | Where-Object { $n -like $_ }).Count -gt 0)
    })
    if ($files.Count -eq 0) { Write-Host "No result files to package in $($script:OutDir)" -ForegroundColor Yellow; return $null }
    try {
        Add-Type -AssemblyName System.IO.Compression
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        if (Test-Path -LiteralPath $zipPath) { Remove-Item -LiteralPath $zipPath -Force }
        $zipStream = [System.IO.File]::Open($zipPath, [System.IO.FileMode]::CreateNew)
        $archive = New-Object System.IO.Compression.ZipArchive($zipStream, [System.IO.Compression.ZipArchiveMode]::Create)
        try {
            foreach ($f in $files) {
                try {
                    $src = [System.IO.File]::Open($f.FullName, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
                    try {
                        $entry = $archive.CreateEntry($f.Name, [System.IO.Compression.CompressionLevel]::Optimal)
                        $dst = $entry.Open()
                        try { $src.CopyTo($dst) } finally { $dst.Dispose() }
                    } finally { $src.Dispose() }
                } catch {
                    Write-Host ("Could not add " + $f.Name + ": " + $_.Exception.Message) -ForegroundColor Yellow
                }
            }
        } finally {
            $archive.Dispose()
            $zipStream.Dispose()
        }
        return $zipPath
    } catch {
        Write-Host ("Packaging failed: " + $_.Exception.Message + ". Upload the files in " + $script:OutDir + " instead.") -ForegroundColor Red
        return $null
    }
}

function Stop-Run([string]$Text) {
    Write-Host ("STOPPED: " + $Text) -ForegroundColor Red
    $zip = Save-Results
    if ($zip) { Write-Host "Upload this one file: $zip" -ForegroundColor Cyan }
    exit 1
}

# Runs a native program, shows its output live, writes it to $LogFile as UTF-8, and returns its
# exit code. stderr is merged as plain text (5.1 would otherwise turn each stderr line into an
# error record, which "Stop" makes fatal). Tee-Object is not used: in 5.1 it writes UTF-16.
function Invoke-Native([string]$Exe, [string[]]$ArgList, [string]$LogFile) {
    $prior = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $writer = New-Object System.IO.StreamWriter($LogFile, $true, $Utf8NoBom)
    $writer.AutoFlush = $true
    try {
        & $Exe @ArgList 2>&1 | ForEach-Object {
            $line = "$_"
            $writer.WriteLine($line)
            Write-Host $line
        }
        $code = $LASTEXITCODE
    } finally {
        $writer.Dispose()
        $ErrorActionPreference = $prior
    }
    if ($null -eq $code) { $code = -1 }
    return $code
}

# Runs git and returns its stdout lines; stderr (progress, hints) never becomes an error.
function Invoke-Git([string[]]$GitArgs) {
    $prior = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $out = @(& git @GitArgs 2>&1 | ForEach-Object { "$_" })
        $script:GitExit = $LASTEXITCODE
    } finally { $ErrorActionPreference = $prior }
    return $out
}

# ---- output folder first, so every later stop still leaves a log and a zip
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
try {
    New-Item -ItemType Directory -Path $ReportsRoot -Force | Out-Null
    $script:OutDir = Join-Path $ReportsRoot ("RUN_" + $stamp)
    New-Item -ItemType Directory -Path $script:OutDir -Force | Out-Null
    # Absolute, because .NET file calls resolve relative paths against the process folder, which
    # in 5.1 is not the PowerShell location.
    $script:OutDir = (Resolve-Path -LiteralPath $script:OutDir).Path
} catch {
    Write-Host "STOPPED: cannot create the output folder under $ReportsRoot : $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
$OutDir = $script:OutDir
try {
    Start-Transcript -Path (Join-Path $OutDir "run_log.txt") | Out-Null
    $script:LogStarted = $true
} catch {
    Write-Host "Transcript not started ($($_.Exception.Message)); the step logs are still written." -ForegroundColor Yellow
}
Write-Host "Output folder: $OutDir"

# ---- 0 preflight
Write-Step "0 preflight"
Write-Host "PowerShell: $($PSVersionTable.PSVersion) ($($PSVersionTable.PSEdition))"
if ($Host.Name -like "*ISE*") { Stop-Run "Run this from a normal PowerShell console, not the ISE (the ISE turns program messages into errors)." }
if (-not (Test-Path -LiteralPath $Py -PathType Leaf)) { Stop-Run "Python venv not found: $Py" }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Stop-Run "git is not on PATH" }
if (-not (Test-Path -LiteralPath (Join-Path $Repo ".git"))) { Stop-Run "Not a git repo: $Repo" }
$sep = [string][System.IO.Path]::DirectorySeparatorChar
$repoFull = [System.IO.Path]::GetFullPath((Resolve-Path -LiteralPath $Repo).Path).TrimEnd('\', '/') + $sep
if (([System.IO.Path]::GetFullPath($OutDir).TrimEnd('\', '/') + $sep).StartsWith($repoFull, [System.StringComparison]::OrdinalIgnoreCase)) {
    Stop-Run "ReportsRoot ($ReportsRoot) is inside the repo; the next run would see its files as local changes. Use a folder outside $Repo."
}

$pyCheck = Join-Path $OutDir "preflight_python.txt"
$code = Invoke-Native $Py @("-c", "import sys, openpyxl, pytest, win32com.client, pythoncom, win32process; print('Python', sys.version.split()[0], '| openpyxl', openpyxl.__version__, '| pytest', pytest.__version__, '| pywin32 OK')") $pyCheck
if ($code -ne 0) { Stop-Run "The venv is missing a package (see above). Run: $Py -m pip install openpyxl pytest pywin32" }

# Excel: a visible Excel may hold the user's work, so the run stops and asks. A hidden Excel
# started by automation (an earlier build or gate that was stopped) is ended with -StopOrphanExcel.
$excel = @(Get-CimInstance Win32_Process -Filter "Name = 'EXCEL.EXE'" -ErrorAction SilentlyContinue)
if ($excel.Count -gt 0) {
    $orphans = @($excel | Where-Object { $_.CommandLine -match '(/automation|-Embedding)' })
    $user = @($excel | Where-Object { $_.CommandLine -notmatch '(/automation|-Embedding)' })
    if ($user.Count -gt 0) { Stop-Run "Excel is open ($($user.Count) window process). Save your work, close Excel, run again." }
    if ($StopOrphanExcel) {
        foreach ($o in $orphans) { Write-Host "Ending hidden automation Excel PID $($o.ProcessId)"; Stop-Process -Id $o.ProcessId -Force -ErrorAction SilentlyContinue }
        Start-Sleep -Seconds 3
    } else {
        Stop-Run "$($orphans.Count) hidden Excel process(es) from an earlier automated run are still running (PIDs $(@($orphans | ForEach-Object { $_.ProcessId }) -join ', ')). Run again with -StopOrphanExcel, or end EXCEL.EXE in Task Manager."
    }
}

# The build embeds VBA in the Dev .xlsm, which needs 'Trust access to the VBA project object model'.
$vbom = $null
foreach ($k in @("HKCU:\Software\Policies\Microsoft\Office\16.0\Excel\Security", "HKCU:\Software\Microsoft\Office\16.0\Excel\Security")) {
    try { $v = (Get-ItemProperty -Path $k -Name AccessVBOM -ErrorAction Stop).AccessVBOM; if ($null -eq $vbom) { $vbom = $v } } catch { }
}
if ($vbom -ne 1) { Write-Host "WARNING: 'Trust access to the VBA project object model' looks off (AccessVBOM=$vbom). If the build stops at VBA_EMBED, turn it on in Excel > Options > Trust Center." -ForegroundColor Yellow }

Set-Location -LiteralPath $Repo
$branch = (@(Invoke-Git @("rev-parse", "--abbrev-ref", "HEAD")) | Select-Object -First 1)
if ($null -eq $branch) { $branch = "" }
$branch = "$branch".Trim()
if ($branch -ne $ExpectedBranch) { Stop-Run "Repo is on '$branch', expected $ExpectedBranch" }
$dirty = @(Invoke-Git @("status", "--porcelain")) | Where-Object { "$_".Trim() -ne "" }
if ($GitExit -ne 0) { Stop-Run "git status failed: $($dirty -join ' ')" }
if (@($dirty).Count -gt 0) { $dirty | ForEach-Object { Write-Host "  $_" }; Stop-Run "Local changes in the repo (listed above). Undo them (git restore . ; git clean -n shows untracked files) or tell Claude." }

# ---- 1 update
Write-Step "1 update"
if ($SkipPull) {
    Write-Host "git pull skipped (-SkipPull)"
} else {
    $code = Invoke-Native "git" @("pull", "--ff-only") (Join-Path $OutDir "git_pull.txt")
    if ($code -ne 0) { Stop-Run "git pull failed (exit $code). Offline? Run again with -SkipPull once the repo is current." }
}
$versionLine = (Select-String -LiteralPath (Join-Path $Repo "src\forge_lite.py") -Pattern "^VERSION = " | Select-Object -First 1).Line
$commit = (@(Invoke-Git @("log", "-1", "--oneline")) | Select-Object -First 1)
Write-Host "Version: $versionLine"
Write-Host "Commit:  $commit"

# ---- 2 tests
if (-not $SkipTests) {
    Write-Step "2 tests (no Excel)"
    # -p no:cacheprovider: no .pytest_cache is written into the repo.
    $code = Invoke-Native $Py @("-m", "pytest", "-q", "-p", "no:cacheprovider", "tests") (Join-Path $OutDir "tests.txt")
    if ($code -ne 0) { Stop-Run "Tests failed (exit $code)." }
}

# ---- 3 test data
Write-Step "3 test data"
if ([string]::IsNullOrWhiteSpace($InputDir)) {
    $zip = Join-Path $Repo "testdata\FORGE_PROD_MIRROR_Run01.zip"
    if (-not (Test-Path -LiteralPath $zip)) { Stop-Run "Test-data zip missing: $zip" }
    $hash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLower()
    if ($hash -ne $ExpectedZipHash) { Stop-Run "Test-data zip checksum mismatch: $hash" }
    # a27c: every test-data file listed in testdata\SHA256SUMS must match (fixtures reach the box byte for byte).
    $sumsFile = Join-Path $Repo "testdata\SHA256SUMS"
    if (-not (Test-Path -LiteralPath $sumsFile)) { Stop-Run "testdata\SHA256SUMS missing" }
    $badSums = @()
    foreach ($line in (Get-Content -LiteralPath $sumsFile)) {
        if ($line -notmatch '^([0-9a-f]{64})  (.+)$') { continue }
        $f = Join-Path $Repo $Matches[2]  # Windows accepts '/' separators
        if (-not (Test-Path -LiteralPath $f)) { $badSums += "$($Matches[2]) (missing)"; continue }
        if ((Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash.ToLower() -ne $Matches[1]) { $badSums += $Matches[2] }
    }
    if ($badSums.Count -gt 0) { Stop-Run ("Test-data checksum mismatch: " + ($badSums -join ", ")) }
    $InputDir = Join-Path $TestDataRoot "Run01_PROD_MIRROR"
    # Start from the zip alone: files left from an earlier unzip would be read as extra scans.
    if (Test-Path -LiteralPath $InputDir) { Remove-Item -LiteralPath $InputDir -Recurse -Force }
    Expand-Archive -LiteralPath $zip -DestinationPath $TestDataRoot -Force
}
if (-not (Test-Path -LiteralPath $InputDir -PathType Container)) { Stop-Run "Input folder not found: $InputDir" }
$csv = @(Get-ChildItem -LiteralPath $InputDir -File -Recurse | Where-Object { $_.Extension -in ".csv", ".txt" })
Write-Host "Input: $InputDir ($($csv.Count) files)"
if ($csv.Count -eq 0) { Stop-Run "No CSV/TXT files in $InputDir" }

# ---- 4 build
Write-Step "4 native build (about 5-10 minutes; Excel runs hidden)"
$buildLog = Join-Path $OutDir "build_console.txt"
$code = Invoke-Native $Py @((Join-Path $Repo "src\forge_lite.py"), "--input-dir", $InputDir, "--out-dir", $OutDir, "--run-id", "R01", "--environment", "DEV", "--com-timeout", "$ComTimeout") $buildLog
$gateFile = (Get-ChildItem -LiteralPath $OutDir -Filter "*_R01_GATE_RESULT.json" | Select-Object -First 1)
$prodFile = (Get-ChildItem -LiteralPath $OutDir -Filter "*_R01_PROD.xlsx" | Select-Object -First 1)
if ($code -ne 0 -or -not $gateFile -or -not $prodFile) {
    Stop-Run "Build failed (exit $code; gate result found: $([bool]$gateFile); _PROD.xlsx found: $([bool]$prodFile))."
}
try {
    $build = Get-Content -LiteralPath $gateFile.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Host ($build | Format-List version, artifact_mode, power_query_live, release_status | Out-String).TrimEnd()
    # a27c: provenance the gate verifies (commit, generator hashes as checked out and LF-normalised, inputs)
    if ($build.provenance) { Write-Host ($build.provenance | Format-List candidate_commit, candidate_tree_dirty, generator_sha256, generator_sha256_lf, run_id, build_id, input_manifest_fingerprint, python_reference_sha256, prod_workbook_sha256 | Out-String).TrimEnd() }
    else { Write-Host "Build manifest has no provenance: the gate will reject it." -ForegroundColor Yellow }
    if ($build.release_blockers) { Write-Host ("Release blockers: " + ($build.release_blockers -join ", ")) -ForegroundColor Yellow }
    Write-Host ($build.metrics | Format-List source_rows, vulnerability_poam, compliance_poam, compliance_baseline_seed_merge_estimate | Out-String).TrimEnd()
    Write-Host ($build.excel_com_full_mode.release_package | Format-List | Out-String).TrimEnd()
    $cff = @($build.excel_com_full_mode.cf_fallback_failures)
    if ($cff.Count -gt 0 -and $null -ne $cff[0]) { Write-Host "Colour fallback rule failed on $($cff.Count) column(s): $(($cff | Select-Object -First 1 | ConvertTo-Json -Compress))" -ForegroundColor Yellow }
} catch {
    Write-Host "Could not read the build result ($($_.Exception.Message)); continuing to the gate." -ForegroundColor Yellow
}

# ---- 5 gate
$gateCode = 0
if (-not $SkipGate) {
    Write-Step "5 Excel workflow check (about 10-15 minutes: three full refreshes at ~2-3 minutes each)"
    $gateCode = Invoke-Native $Py @((Join-Path $Repo "tools\dev_workflow_gate.py"), "--workbook", $prodFile.FullName, "--expected", $gateFile.FullName, "--total-budget", "$GateTotalBudget") (Join-Path $OutDir "gate_console.txt")
}

# ---- 6 package
Write-Step "6 package results"
Write-Host ""
if ($SkipGate) {
    Write-Host "Build finished; gate skipped." -ForegroundColor Yellow
} elseif ($gateCode -eq 0) {
    Write-Host "GATE: PASS" -ForegroundColor Green
} else {
    Write-Host "GATE: FAIL (exit $gateCode; expected while open items remain; the report says which checks)" -ForegroundColor Yellow
}
$resultZip = Save-Results
if ($resultZip) { Write-Host "Upload this one file: $resultZip" -ForegroundColor Cyan }
try { Invoke-Item -LiteralPath $OutDir } catch { }
exit $gateCode
