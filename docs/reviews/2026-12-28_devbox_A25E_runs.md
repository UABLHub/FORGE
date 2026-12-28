# Dev box runs, V25.1 LITE A25E, 2026-12-28 07:20 and 08:20 ET

Both runs: tests 75/75 on Windows (after the .gitattributes fix), native build OK, privacy on, macros off.

## Run 1: mirror corpus, gate FAIL (A25 is about 13 times slower natively)
Build-time synchronous refresh per table (from build_com_checkpoints.log):

| Table | A25C (06:41) | A25E (07:22) |
|---|---|---|
| Raw Source | 47 s* | 9 s |
| Needs Classification | 15 s | 379 s |
| Vulnerability POAM | 51 s | 828 s |
| Compliance POAM | 20 s | 623 s |
| Application POAM | 14 s | 407 s |
| Compliance Baseline | 23 s | 45 s |

*The first refresh includes Excel's cold start.

The gate's T1 refresh: Needs Classification 373.9 s, then Vulnerability POAM had no progress for 600 s and was
stopped. Every other failure follows from that stall. ChatGPT's A25 passed every static check
(replay, 74 tests, 0 cell diffs), but static checks can't measure the M engine's cost.
**Decision: A25 withdrawn (A25F = A25D's M).** The patch is kept in history/withdrawn/ for root-cause
analysis by ChatGPT.

## Run 2: edge fixture (7 rows), gate FAIL on one real difference
151 checks, 6 failed, all the same row in T1/T2/T3:
- Plugin 10 POAMRowKey: Python `...NON BREAKING SPACE`, Excel `...NON\u00a0BREAKING SPACE`.
  Python's `\s` covers all 29 str.isspace characters; M's fxNormOutput only space/tab/CR/LF.
  **Fixed in a25g** (Text.SplitAny over the Python set).
- Confirmed natively: Security Center date parsing in M (A24B: High due 2026-01-22, CAT II
  2026-04-01), alias precedence, missing/blank/whitespace fallbacks, Plugin ID 9/10/100/ALPHA
  ordering, sorted host lists (A25C), the amber CF rule present (A25D).
- SourceRowCount `2.0` vs `2` is representation only; the gate treats them as equal.
