# A27L — diagnostic signal scanning, native A/B required

**DRAFT / NEEDS NATIVE A/B.** Keep the verified A27J folder/colour/Info/CVE candidate separate from performance experiments. No performance gain has been established in Excel. A27J's header-lexer change does not account for FORGE's 16-minute real-export refresh.

## Independent measurements

Compare the following independently, in separate test-only checkouts, on the same machine and the same files:
- **A:** A27J at `c3c97755a321eb9d22af626e828a91a9cfccf978` (test-only Windows path follow-up to verified `41a2801`, unchanged generator).
- **B:** reviewed A27L signal-scan candidate. Keep the existing normalized-table buffer and record materialization boundary in this comparison, so signal-scan changes are the only variable.
- **Optional C:** record materialization experiment, applied to B only, preserving the original buffer. Do not enable it in B. The A25E result was 13× slower in native Excel, despite favorable static analysis.
- **Optional D:** buffer experiment, applied to B only (not C), removing the inherited all-row evidence-bearing NormalizedSource buffer. Do not add a replacement wide buffer. Retain the existing narrow key/match buffers; retain the inherited group-level boundaries until they have their own timings. Removing a buffer may save memory but cause repeated Mashup evaluation; it is not assumed to be faster.

Do not combine C and D until each has passed its own A/B. Do not move or merge the frozen production branch.

## Workloads

1. `testdata/FORGE_PROD_MIRROR_Run01.zip` (10,923/560/123/97/0/0).
2. `testdata/FORGE_A25_EDGE/inputs` (7/4/1/1/0/0).
3. `testdata/FORGE_A27J_MULTILINE_Run01.zip`: 10,000 records, 20–60 physical lines per Plugin Text field, commas and escaped quotes. Expected 10000/500/0/0/0/0 in the Python lane of A27J. Extract once into a common external input directory. It contains only RFC5737 documentation IPs and invented text. Verify the repository ZIP SHA256 and compare the exact same files in every run.

Run the existing operator script in isolated clones as described in [A27J_NATIVE_AB_PLAN.md](A27J_NATIVE_AB_PLAN.md): because the runner requires the local branch name `track-a/rc87-hardening`, use a **local-only** alias in each clone at the exact reviewed SHA, always `-SkipPull`; never push or pull this alias. Do not modify Steven's production checkout. Use the same Python/Excel builds, Fast Data Load setting, privacy levels ON, macro-free _PROD, power settings and time budgets. Alternate A/B order, ideally two repeats per workload, with no other Excel sessions.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\ACAS\FORGE_A_AB\tools\Run-ForgeDevTest.ps1 -Repo C:\ACAS\FORGE_A_AB -SkipPull -InputDir C:\ACAS\FORGE_Multiline_AB -ReportsRoot C:\ACAS\Reports\A27J_AB
powershell -NoProfile -ExecutionPolicy Bypass -File C:\ACAS\FORGE_B_AB\tools\Run-ForgeDevTest.ps1 -Repo C:\ACAS\FORGE_B_AB -SkipPull -InputDir C:\ACAS\FORGE_Multiline_AB -ReportsRoot C:\ACAS\Reports\A27L_AB
```

Use Steven's usual `-Py` path if it differs from the script default. Native build / gate budgets must be identical (if a higher budget is needed for the slower synthetic case, rerun both with the same `-ComTimeout` and `-GateTotalBudget` values). A timeout is a censored timing, not a successful refresh time. Record T1/T2 separate per-table times, T3 refresh wall time separately from pending-calculation grace, workbook size, all six counts, and every advisory/parity difference. The gate's PASS is mandatory but advisory differences must be reviewed; it is not evidence of exact parity by itself. Test save/reopen and production parameter retarget with privacy enabled.

## Cost hypothesis and boundaries

- A27J builds a concatenated all-field string and then cuts to 3,000 characters for DB diagnostics; it also uppercases the chosen entire evidence string for application diagnostics. Removing those operations means the amount of signal text examined follows named signal-field length, not arbitrary cell or evidence length. `Comparer.OrdinalIgnoreCase` avoids allocating uppercased whole copies. It does not make a long **named** description free.
- The synthetic multiline ZIP contains 21,329,726 Plugin Text characters of 22,744,421 total CSV field characters (93.8%). The old two diagnostic paths each incorporate that evidence; the named-field path no longer does. That is a text-work estimate, not an Excel timing prediction.
- A27J already scans only the scanner CVE and named text-provenance fields, never Plugin Output for CVE. Keep that priority and whole-token semantics.
- No arbitrary 500-/3,000-character evidence signal prefix is assumed safe. DB/application diagnostic context derived only from arbitrary fields or evidence is deliberately no longer inferred; explicit fields are checked in full. Actual compliance grammar, CAT, scanner-result lines, remediation, POAM grouping and stable identity rules are not deliberately changed.
- D3 must still retain records containing nonempty unrecognized columns. A metadata-only diagnostic check must not lose such findings.
- Full evidence parsing for required signals/control/results/keys and downstream group joins still incurs text-dependent cost. Repeated per-table NormalizedSource evaluation remains a separate native cost. Existing release constraints: exactly six loaded queries, no loaded-table readback, no new source+query combination (literal pInputFolder parameter excepted), no macros, privacy on. A27L does not add a buffer over evidence-bearing data.
- Do not infer native speedup from Python timing, a parser pass or algorithmic arguments. Only the native comparison decides whether any experiment ships.

Compare Python lanes independently with `tools/compare_a27l_corpora.py` against both exact code versions (all rows/columns, fixed date); it cannot execute native M.
