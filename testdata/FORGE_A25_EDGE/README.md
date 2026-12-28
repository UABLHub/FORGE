# A25 native Excel edge fixture

These three UTF-8 CSVs are synthetic (documentation-range IPs); they are not
part of the mirror ZIP. Point FORGE specifically at `inputs`, not this parent
folder. No production data, workbook, or manual state is required.

## Expected Python lane

`expected_python.json` is a pinned snapshot of the stable cells of all three
operator sheets, including whole keys / list order, and the build counts
**7 / 4 / 1 / 1** (source / vulnerability POAM / compliance POAM / compliance
baseline). Only LastModified and SLAStatus (clock-dependent) are omitted.
Dates are ISO calendar dates; blank Excel cells are JSON null. The automated
fixture test actually runs the Python static build and checks this snapshot.

| Case | Expected |
|---|---|
| Plugin 9 | Display OUTPUT_WIN_SENTINEL, not TEXT_LOSE_SENTINEL |
| Plugin 10 | Blank and whitespace-only Plugin Output both fall back to identical Plugin Text, retain smart quotes, em dash and NBSP; group 2 source rows into 1 POAM |
| Plugin 100 | Missing Plugin Output header falls back to Plugin Text |
| ALPHA | Nonnumeric ID retained; both text aliases whitespace-only, blank output |
| Vulnerability ID order | 10, 100, 9, ALPHA; VUL00001 through VUL00004 (existing ordinal ordering, not the future stable-lifetime ID rule) |
| Plugin 200 | Display COMP_OUTPUT_SENTINEL / Result: PASSED, but scanner result FAILED (Plugin Text takes precedence for scanner parsing); High, CAT II, Compliance POAM |
| Plugin 201 | PASSED, Info, Compliance Baseline |
| Security Center date | Jan 1, 2026 08:00:00 EST; High due 2026-01-22, CAT II due 2026-04-01 |
| Sorted lists | Plugin 10 host list is edge-a then edge-z despite opposite source arrival; EvidenceVariantKeyList is sorted by the full encoded key, not the host label |

The NBSP inside Plugin 10 tests full output, the existing grouping normalization
and the full EV1 evidence encoding separately. Python's POAMRowKey collapses
that NBSP to an ordinary space; the evidence key retains it. Native Power Query
may disagree on Unicode whitespace; this is a diagnostic probe, not an assertion
that static checks prove native parity. Do not relax the exact gate to hide
a mismatch. Record it separately from mirror performance; a failure is useful.

## Dev runner

First run the regular mirror workflow on A25C. Once A25 is replayed/merged,
run exactly the same mirror workflow again (same Dev box, input and settings).
Keep lifecycle and lifetime-ID changes out of this comparison. Then run the
small edge fixture separately on the merged branch:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\ACAS\FORGE_A14\tools\Run-ForgeDevTest.ps1 -InputDir C:\ACAS\FORGE_A14\testdata\FORGE_A25_EDGE\inputs
```

The runner generates the Python reference from those same CSVs and the exact
workflow gate compares refreshed output to it. Preserve its result ZIP as a
separate run. The pinned JSON is a regression oracle for the Python lane;
it is not a replacement for an Excel refresh. Do not compare the seven-row
fixture timings with the mirror timings.
