# A27J — native Power Query A/B and prod folder retarget plan

**Not natively tested.** A27J starts from the frozen Dev-PASS e6f80e0, not from A28A. Do not merge until Claude/Gemini review and Steven's controlled native runs. The input-folder parameter and performance change must be verified using real Excel with privacy levels ON and macros OFF.

## A/B workload
The repository's `tools/make_multiline_perf_fixture.py` generates five deterministic UTF-8 CSV files (10,000 scanner rows, each Plugin Text 20–60 physical CRLF lines inside quotes, commas and escaped quotes, no blank physical lines). It uses only RFC 5737 documentation IPs and invented finding text; no customer data. The same data is checked in as `testdata/FORGE_A27J_MULTILINE_Run01.zip`. Extract that archive into an otherwise empty folder (the archive contains a top-level `FORGE_Multiline_AB` directory), or generate into an empty directory once, and keep it unchanged for both versions:

```powershell
py C:\ACAS\FORGE_A27J_AB\tools\make_multiline_perf_fixture.py C:\ACAS\FORGE_Multiline_AB
```

The expected input is **10,000 genuine source rows**, ~23.66 MB across five files. The generator prints a SHA-256 for each file. Compare the exact same files for A and B.

## Checkout and run
Use two clean, separate test-only clones, one of the frozen base e6f80e0 and one of the **reviewed A27J commit**. The runner checks its local branch name and defaults to pulling track-a/rc87-hardening; in the isolated A27J clone only, make a local untracked-by-remote branch alias named track-a/rc87-hardening pointing to the verified A27J commit, then always use `-SkipPull`. Do not push that alias or modify the existing prod candidate.

```powershell
git clone --branch track-a/rc87-hardening https://github.com/UABLHub/FORGE.git C:\ACAS\FORGE_A27F_AB
git -C C:\ACAS\FORGE_A27F_AB rev-parse HEAD
git clone --branch chatgpt/a27j-prodfix https://github.com/UABLHub/FORGE.git C:\ACAS\FORGE_A27J_AB
git -C C:\ACAS\FORGE_A27J_AB switch --no-track -c track-a/rc87-hardening <REVIEWED_A27J_SHA>
git -C C:\ACAS\FORGE_A27J_AB rev-parse HEAD
```

Confirm A is exactly e6f80e0 and B exactly reviewed A27J. Use the same existing Dev venv path for both; adjust only if your installation differs. The results directories must be outside the test clones.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\ACAS\FORGE_A27F_AB\tools\Run-ForgeDevTest.ps1 -Repo C:\ACAS\FORGE_A27F_AB -SkipPull -InputDir C:\ACAS\FORGE_Multiline_AB -ReportsRoot C:\ACAS\Reports\A27F_AB
powershell -NoProfile -ExecutionPolicy Bypass -File C:\ACAS\FORGE_A27J_AB\tools\Run-ForgeDevTest.ps1 -Repo C:\ACAS\FORGE_A27J_AB -SkipPull -InputDir C:\ACAS\FORGE_Multiline_AB -ReportsRoot C:\ACAS\Reports\A27J_AB
```

Also use the same runner on each clone with the existing mirror input (and A25 edge). For a separate small logic check, use the test cases in `tests/test_a27j_cve_provenance.py` and `tests/test_a27j_summary_routing.py`: Info vulnerability with a Plugin ID and an explicit scanner CVE stays source-only; Info compliance stays on Baseline; a contextual CVE belongs only in Referenced CVEs; a scanner-closed Vulnerability/Application row retains its routing. Check the live residual and static as-of-build breakdown separately. Capture the per-table T1 and T2 times, T3 RefreshAll time and pending-calculation advisory separately, raw row counts, POAM counts, exact advisory diffs and gate PASS/FAIL. Keep Excel build, Fast Data Load setting, privacy levels, workbook state and machine load the same. Prefer two repeats each in alternating order.

Record Raw Source timing separately. The old quote-delimiter accumulator was quadratic in delimiter count and could produce a deep lazy chain. A27J replaces it with a linear buffered list iterator and buffers the optional logical-record strip. However, the header probe only scans the first 100 physical lines / 1 MiB in each file, so **it is not yet established that this was the cause of the 16-minute prod refresh**. If Raw Source is fast while POAM tables are slow, profile NormalizedSource/evidence work and per-route re-evaluation instead. Do not claim an improvement until measured.

## Parameter retarget (separate native proof)
1. Build a macro-free A27J `_PROD.xlsx` with input folder A, save a copy and record all six loaded row counts. Prepare folder B with a small *different* synthetic dataset and known different count/sentinel finding.
2. Open the copy with macros OFF. In Excel Data > Queries & Connections, open Power Query Editor, Home > Manage Parameters, set `pInputFolder` to B (plain path, no quotes). Apply/Close & Load. If Excel exposes Data Source Settings > Change Source, verify it updates the effective folder and does not replace/remove the parameter.
3. Set Organizational privacy both sources; don't disable privacy. Refresh All. Confirm **Raw Source contains B, not A**, and other five tables and Summary reflect B. Save, close, reopen and repeat Refresh All. The Lite Config label must not be treated as an editable path.
4. Confirm six loaded tables, no VBA, no Formula.Firewall / DataSource.NotFound, no Excel error cells, and no repair prompt. A literal-only query parameter is expected to be privacy-firewall compatible, but only this native test proves it.

The provenance-bound automated gate for the originally built workload is not a substitute for this retarget test; it intentionally expects the original build's input manifest. Keep real client finding data in prod.
