# Build / COM / gate / runner review (worker: build_gate)

Copy reviewed: `/home/claude/swarm/build_gate` (base 7ea9bbe). Evidence: `docs/reviews/2026-12-27_devbox_A22_workflow_gate.{md,json}`, the A22 `build_console.txt` and `gate_console.txt` uploads, and the A16 and A22 `_PROD.xlsx` packages, which I inspected as zip/XML.

Result: `python3 -m pytest -q tests/` gives **56 passed, exit code 0** (it was 44). The runner parses with 0 errors under pwsh 7.4, and I dry-ran 17 branches with stub python and git.

## Findings

### F1 HIGH: a real hang during Refresh All would never be stopped (heartbeat with no cap)
- **Evidence:** In a23 the heartbeat thread writes `REFRESH_ALL_RUNNING` every 15 s for as long as `wb.RefreshAll()` blocks. `--total-budget` is only checked in the loop *after* RefreshAll returns. That loop never runs while RefreshAll is blocked, and when the refresh is synchronous there is nothing left for it to wait on anyway. So if Excel truly hangs, the gate runs forever, because the heartbeat makes the inactivity watchdog think everything is fine.
- **Fix (gate):** There is now one heartbeat thread for the whole child process, and it is aware of the current stage. It beats only during `REFRESH_BEGIN` (one table, capped by the new `--table-cap`, default 1500 s) and `REFRESH_ALL` (capped by `--total-budget`). Past its cap it writes `OVER_BUDGET` once and stops. The parent sees this and kills the child and Excel straight away, and records `OVER BUDGET: Refresh All (--total-budget) still running after Ns`. Every other stage has no heartbeat, so `--inactivity` still catches a hang there.
  - T3 now records `{"started": true}` before it begins. The verdict says "started but did not finish (over --total-budget …)" instead of "did not run", and the md no longer prints "Nones".
  - The probe after RefreshAll always runs at least once, even when the budget is already used up. Before, a budget of 0 left meant "nothing still refreshing" passed without anything being checked.
- **Verified:** `tests/test_dev_gate_watchdog.py` runs the real parent/child against a fake Excel (`tests/fake_com`).
  - (a) A 4 s Refresh All with `--inactivity 2` passes, so the heartbeat works.
  - (b) A 60 s Refresh All with `--total-budget 2` is killed, reported as OVER BUDGET, and keeps the T2 snapshot.
  - With the heartbeat effectively off, the same setup reproduces the A22 error exactly: `STALLED … at REFRESH_ALL`.
- **Confidence 5.**

### F2 MED: is the heartbeat thread safe during the blocking COM call? Yes, with caveats
- pywin32's `PyIDispatch::Invoke` releases the GIL (`PY_INTERFACE_PRECALL`), so another Python thread runs while the STA main thread waits inside RefreshAll.
- The thread never touches COM, so it needs no `CoInitialize`.
- Two real risks remained, and both are fixed:
  - (1) The main thread and the heartbeat could both write the progress file at the same moment. Writes are now under a lock.
  - (2) `write_text` can briefly raise `PermissionError` on Windows (antivirus, or the parent reading at that instant). If that happened in the main thread's `mark()`, the whole test aborted. If it happened in the heartbeat, the thread died silently and the watchdog fired 600 s later. Writes now retry 3 times and never raise.
- **Confidence 4.** The GIL release is from my knowledge of pywin32; I could not run it on Windows.

### F3 MED: one slow table could be killed as a "stall"
- **Evidence:** `qry_NormalizedSource` takes 389–390 s, and `--inactivity` is 600. Per-table refresh had no heartbeat, so a 1.6× slowdown (bigger scans, a loaded box) kills T1 as STALLED.
- **Fix:** `REFRESH_BEGIN` now has a heartbeat, capped by `--table-cap`, as in F1.
- **Confidence 5.**

### F4 MED: killing by PID could leave a stray Excel that blocks the next run
- The PID from `GetWindowThreadProcessId(excel.Hwnd)` is correct for DispatchEx.
- Gaps:
  - If no PID was recorded (DispatchEx hung, or an `excel_pid_error`), nothing was killed.
  - `proc.wait()` was never called.
  - If `excel.Quit()` hung after the child exited, a hidden EXCEL.EXE stayed behind. The runner's preflight then refused every later run ("Excel is running").
- **Fix (gate):**
  - Fallback to the tasklist diff of EXCEL.EXE PIDs before and after the child started, never touching a PID that existed before (unit-tested).
  - `taskkill /F /T`, and `proc.wait(15)`.
  - After a normal exit, the gate's own Excel is ended if it is still alive after 5 s.
  - A non-zero exit of the child is reported as an error.
  - The copy step gives a plain message when the old `_WORKFLOW_TEST.xlsx` is locked.
- **Fix (runner):** Preflight now tells a user Excel (stop and ask) apart from a hidden automation Excel (`/automation -Embedding` on its command line). The new `-StopOrphanExcel` ends only the hidden ones.
- **Caveat:** the fallback diff could include an Excel the user opened during the run, and only in the case where no PID was recorded. The build's `_list_excel_pids` diff has the same property.
- **Confidence 4.**

### F5 HIGH: a failing build or test step produced no upload zip
- **Evidence:** the failure branch of step 4 ran `Compress-Archive` while `Start-Transcript` still held `run_log.txt`, which is among the `.txt` files it picks. In 5.1, Compress-Archive fails on a file that is in use. With `ErrorActionPreference Stop` the script ends before `Stop-Run`, so there is no zip and the transcript is never closed. Test failures, preflight stops and pull failures never zipped at all.
- **Fix:**
  - The output folder and transcript are created first, before preflight.
  - Every `Stop-Run`, and the normal end, calls `Save-Results`. It stops the transcript, then writes the zip with `System.IO.Compression` and opens each file with `FileShare.ReadWrite`, so a held file cannot break it. A file that cannot be added is listed and skipped.
  - The zip now also takes `*.md`, `*.log` (the new build checkpoint logs), the raw/progress/cfg JSON and `*_PYTHON_REFERENCE.xlsx`. It excludes `_WORKFLOW_TEST.xlsx` and itself.
- **Verified** under pwsh with stubs: a zip is produced on build failure, test failure, pull failure, missing package, normal FAIL and normal PASS.
- **Not verified on 5.1:** locked-file behaviour (Linux has no mandatory locks).
- **Confidence 4.**

### F6 MED: the logs were UTF-16
- **Evidence:** `file` reports the A22 `build_console.txt` and `gate_console.txt` as "UTF-16, little-endian". Tee-Object in 5.1 has no `-Encoding` and writes Unicode.
- **Fix:** `Invoke-Native` writes through a UTF-8 (no BOM) `StreamWriter` and echoes with `Write-Host`, so the transcript still captures it.
- Also set: `PYTHONUNBUFFERED=1` (build output was block-buffered on a pipe, so nothing showed for minutes) and `PYTHONIOENCODING=utf-8`, with `[Console]::OutputEncoding` = UTF-8 inside a try. A non-cp1252 print would otherwise raise `UnicodeEncodeError` when stdout is a pipe.
- **Not set:** `PYTHONUTF8`. It would change the default encoding of file reads in the generator.
- **Verified:** dry-run logs are UTF-8, and a "→" round-trips.
- **Confidence 5.**

### F7 MED: other runner fixes for PS 5.1 and second runs
- Trailing `\` on quoted folder arguments (`"C:\My Data\"` reaches python as `C:\My Data"`): stripped (`Get-CleanPath`).
- `(git branch --show-current).Trim()` threw a null-method error on detached HEAD, and needs git ≥ 2.22. It now uses `rev-parse --abbrev-ref HEAD` through `Invoke-Git`, which merges stderr so git hints never become fatal.
- `git pull` with `Stop`: the `-SkipPull` switch is for an offline Dev box, and the pull goes through `Invoke-Native`.
- Fail fast before a 20-minute build:
  - A venv import check (openpyxl, pytest, win32com, pythoncom, win32process).
  - A warning when `AccessVBOM` is not 1, since the build stops at VBA_EMBED without it.
  - A refusal when ReportsRoot is inside the repo, which would make the next run "dirty".
  - A refusal in the ISE, which turns native stderr into errors.
- Clean-tree check and second run:
  - `.pytest_cache/`, `__pycache__/` and `*.xlsx` are git-ignored, so the run's own files did not trip it.
  - pytest now also runs with `-p no:cacheprovider`.
  - Back-to-back runs pass, with a new `RUN_<stamp>` folder each time.
  - The test-data folder is deleted and unzipped again each run, so stray CSVs are not read as scans (verified).
- Paths are passed with `-LiteralPath`. OutDir is made absolute, because .NET resolves relative paths against the process folder, which in 5.1 is not `$PWD`.
- The time estimate in the message was wrong. The gate is about 60–70 min (T1, T2 and T3 at ~19 min each), not 20–40.
- The script now exits with the gate's exit code.
- ExecutionPolicy: under a GPO `MachinePolicy`/`UserPolicy`, `-ExecutionPolicy Bypass` is ignored. This is documented in the header; it cannot be fixed in a script.
- **Confidence 4.**

### F8 MED: verdict paths that gave a false PASS or an unclear FAIL (unit tests added)
- **Parity with no common columns passed.** When headers did not intersect, `cols=[]`, both sides counted the same number of empty tuples, and `missing_in_excel` was empty. There is now a new check that `POAMRowKey` is among the compared columns. (`test_parity_without_the_row_key_fails`)
- **"Clear leaves no data" passed when every table was unreadable.** `all()` over zero integers is true. Every value must now be an int equal to 0. (`test_clear_with_unreadable_tables_fails`)
- **A missing amber rule was never caught.** The CF check only required `count > 0`, and every column has the equality rules. There is a new check, "unexpected-value (amber) rule on X". It would have failed A16 and A22. (`test_missing_amber_rule_fails`)
- **The T3-killed message**, as in F1. (`test_refresh_all_started_but_killed_says_so`, `test_watchdog_reason`)
- Checked and found correct:
  - Expected counts come from the build.
  - Parity uses the T2 snapshot when T3 is killed.
  - The snapshot is taken after T2 and again after T3 (T3 overwrites T2).
  - Date and float normalisation.
  - A single-cell `DataBodyRange` was turned into a list of characters. That is fixed, an edge case only.
- **Confidence 5.**

### F9 MED: VISUALS_CF_FAILED. The likely cause, and the evidence that is missing
- **Evidence:** Neither the A16 nor the A22 `_PROD.xlsx` contains a single `cfRule type="expression"`. All 13 operator columns hold exactly their equality rules: Severity 6, Status 4, CAT 4, SLAStatus 6, Justification 7, on `X2:X1048576`. So the fallback failed on **every column, systematically**, not once. The A22 console shows it once only because the parent samples the progress file every 0.75 s and dedups on stage plus query.
- **Most likely causes from the code, in order:**
  - (1) The A1-relative add depended on `ws.Activate()`/`Cells(2,col).Select()` in a hidden DispatchEx Excel with ScreenUpdating off. Either Select raised (`VISUALS_CF_ANCHOR_FAILED` is marked and then overwritten within milliseconds), or Excel rejected the A1 formula string. That happens if the user's Excel is set to R1C1 or uses a non-comma list separator, because `FormatConditions.Add` parses Formula1 in local notation.
  - The formulas are 70–192 characters, under the 255 limit, so length is ruled out.
- **What a23 does:** it removes the active-cell dependence and the R1C1-preference cause. It does **not** fix a non-English or non-comma locale, where `RC` and the comma would also be wrong.
- **Where the real error text is:** `%TEMP%\FORGE_LITE_V25_STAGE\R01_20261227-220244_*\forge_com_helper_stdout.log` on the Dev box, which has every checkpoint with its error. **Ask the user to upload it.**
- **Fix:** patch a25 copies that log to the output folder on every build from now on (F10), and the gate now fails when the amber rule is missing (F8).
- **Confidence: 2** on the exact cause, **5** that it is systematic.

### F10 MED: the generator's COM path (patch a25)
- **The helper checkpoint log never left %TEMP%:** a25 copies `build_com_checkpoints.log` and `build_com_stderr.log` to out-dir on the timeout path and after the helper finishes, whether it succeeded or failed.
- **`--com-timeout` defaulted to 300 s:** the watchdog counts seconds since the last *new* checkpoint, and one table refresh takes 390 s, so any manual build without `--com-timeout` is killed in `SYNC_REFRESH_TABLE_BEGIN | qry_NormalizedSource`. The default is now 1800. The runner already passed 1800; the hard ceiling is max(1800, 4×) = 7200 s, against a ~20-minute build, which is fine.
- **The outer `VISUALS_CF_FAILED` was only a mark:** it is now also appended to `cf_fallback_failures`, and the runner prints a warning when that list is not empty.

### F11 LOW: other COM-path observations (no change made)
- **a22 date NumberFormat:** one `Range(2..1048576).NumberFormat` call per date column. Excel stores it as a range or column style, so the cost is negligible: about 4 calls per sheet and no per-cell work. It is correct (English format codes, `PreserveFormatting=True` keeps it through a refresh) and cosmetic for parity (values are normalised).
- **a23 ReferenceStyle:** settable with Excel invisible as long as a workbook is open, which it is. It is restored in `finally` on the inner path, and the read happens inside the outer try. If the process is killed mid-rule, nothing is persisted, because Excel writes its options only on a clean Quit. The save happens after the restore, so `refMode` is A1.
- **SaveAs 52, then 51 with DisplayAlerts=False:** the VBA is dropped silently, which is intended. The extra `wb.Save()` after the first SaveAs is redundant but harmless.
- **FastCombine** is True during the build and False before save. A failure to set it is swallowed, but `release_package_check` reads the firewall flag from the saved package and raises a blocker, so it is covered.
- **Failures swallowed while the build still reports success:**
  - `Validation.Add` (dropdowns): `except: pass`, not checked by any gate. I suggest a gate check.
  - Sheet hide or show: `except: pass`.
  - `qry_NeedsClassification` refresh errors are tolerated, but the gate's T1 catches them.
  - A failed `_PROD.xlsx` SaveAs leaves `success=True` but raises a blocker and exits 0. The runner catches it because it requires `*_R01_PROD.xlsx`.

## Changes made

| File | Change | Verified by |
|---|---|---|
| `tools/dev_workflow_gate.py` | Stage-aware capped heartbeat (`--table-cap`, `--total-budget`, hidden `--heartbeat` for tests); locked, retrying progress writes; OVER_BUDGET kill; PID fallback and cleanup after a hung Quit; T3 `started` marker and at-least-once probe; 3 new verdict checks; locked-copy message; md T3 line; single-cell snapshot fix | `tests/test_dev_gate.py` (+6 tests), `tests/test_dev_gate_watchdog.py` (2 end-to-end tests with a fake Excel) |
| `tests/fake_com/` (new) | stub `pythoncom`, `win32process`, `win32com.client` (fake Excel; timings set by environment variables) | used by the watchdog tests only |
| `tests/test_dev_gate.py` | the good-report fixture now includes the amber rule; 6 new tests | pytest |
| `tools/Run-ForgeDevTest.ps1` | rewritten per F4–F7: zip on every exit, UTF-8 logs, env vars, path cleaning, orphan Excel, `-SkipPull`, `-StopOrphanExcel`, `-GateTotalBudget`, `-TestDataRoot`, import/VBOM/ISE/repo-location checks, exit code | pwsh 7.4 parse (0 errors); 17 dry-run branches with stub python and git: happy FAIL, PASS, build fail, test fail, pull fail, SkipPull, missing package, empty branch, dirty tree, user Excel, orphan Excel, orphan plus `-StopOrphanExcel`, bad input, input path with spaces and trailing slash, ReportsRoot inside repo, second run, relative ReportsRoot. Not run on 5.1. |
| `tools/patches/a25_build_diagnostics.py` (new) | anchor-checked; refuses a second application; helper logs to out-dir, `--com-timeout` 1800, outer CF failure recorded. VERSION not bumped (left to the coordinator) | replayed on pristine `HEAD:src/forge_lite.py`, byte-identical to my patched copy; `tests/test_a25_build_diagnostics.py` (4 tests) |
| `src/forge_lite.py` | result of applying a25 (no hand edits) | the full suite |

`python3 -m pytest -q tests/` gives 56 passed, `PYTEST_EXIT=0`. Nothing is committed; these are working-tree changes in `/home/claude/swarm/build_gate`.

**For the user's next run:**
1. `powershell -NoProfile -ExecutionPolicy Bypass -File …\Run-ForgeDevTest.ps1` (add `-StopOrphanExcel` if a hidden Excel is left from A22).
2. Upload `FORGE_RESULTS.zip`.
3. Also upload the A22 `forge_com_helper_stdout.log` from %TEMP%, if it still exists.
