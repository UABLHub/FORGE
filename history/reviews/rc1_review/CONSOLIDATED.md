# RC1 cross-review — consolidated findings (2026-12-28 12:30 ET)

Sources: Claude reviewers R1 (product logic), R2 (parity), R3 (adversarial), R4 (native performance),
R5 (Windows run rehearsal); ChatGPT (own workers plus an independent verifier; reproduced on the GitHub
commit); Gemini (Excel/Power Query expert answers). Candidate: rc1/int 84de359.

**Verdict (unanimous where stated): HOLD. RC1 is not the next Dev run.** The architecture is sound
(six loads, connection-only diagnostics, no A25 patterns; predicted Refresh All 130–160 s vs A25C's 121 s,
R4), the input-safety and routing work largely holds, and the Windows run would execute cleanly (R5).
Lifecycle integrity is the blocking area: FORGE must never silently attach one finding's owner, evidence
or closure to another finding.

## BLOCKERS
| # | Finding | Found by |
|---|---|---|
| B1 | **POAM ID reuse across months**: the 3-character code is collision-checked only among this month's rows, so a new finding can get a fixed finding's ID and inherit its closure and evidence ("Matched") | R3, ChatGPT B01, R1 MAJOR-6 |
| B2 | **IDs not stable for life**: the code grows from 3 to 5 characters and shrinks back as collisions appear and disappear; rank-based suffixes can SWAP two findings' IDs after a title change, moving notes between findings | R3, R1, ChatGPT B02 |
| B3 | **MatchStatus does not report what Power Query actually applied**: shows Matched for ambiguous or competing rows that were dropped; host order or trailing spaces make the formula disagree with PQ; an ID-only row matches blank cells. Migration counts are therefore untrustworthy | R2 M1, R5 MAJOR-1, ChatGPT B04, R3 |
| B4 | **Closure verification**: a rejected closure gets "Closure verified" when the check later passes; an ID-only compliance closure never verifies; a title update loses the evidence | ChatGPT B03, R1 MAJOR-2 |
| B5 | **Emoji and other non-BMP characters**: M's Character.ToNumber errors on surrogate halves, giving an error POAM ID that likely breaks the whole POAM load; also in the cut guards of fxNormOutput, FindingKey and fxCapText | R2 B1 |
| B6 | **Duplicate headers across files**: M resolves alias precedence after combining files, Python per file, so different findings result | ChatGPT B05 |
| B7 | **D3 incomplete**: an unclassified Medium/Low/Info is routed as Informational/Source Pivot Only instead of Needs Classification (and R1 saw Mediums on the POAM) | ChatGPT B06, R1 |
| B8 | **Gate can PASS with mandatory sections missing**; it rejects a valid zero-compliance dataset; T3 doesn't prove Refresh All actually refreshed; Python-expected Excel errors compare equal | ChatGPT B07/M10, R5 |

## MAJOR
- Silent total loss from a file: preamble longer than 30 lines, a preamble line taken as the header, a non-ACAS CSV; summary counts only ERROR (R3, R1 MAJOR-4). Valid UTF-8 containing U+FFFD re-read as cp1252; a stray NUL triggers false UTF-16 (ChatGPT M08).
- Reopened needs Baseline Seed history that nothing updates in prod (R1 MAJOR-3, ChatGPT M04) — **decision**.
- Dropdowns on query-loaded POAM sheets invite edits that refresh erases; no monthly runbook for adding Manual State rows (R1 MAJOR-5).
- Lifecycle never exercised natively: mirror Manual State is empty, every new metric is 0 (R1 MAJOR-7, R5 MAJOR-2, ChatGPT §7) — **decision on the test run**.
- Performance at prod scale, invisible to the mirror: the unbuffered grouped table feeds both the matcher and the overlay (2–3x re-run once Manual State has rows), so add Table.Buffer (R4 F1); six volatile quadratic distinct-count summary formulas take 3.3 s per edit at 5k rows (R4 F2, ChatGPT M12, which also found wildcard miscounts); MatchStatus 5.5 s per refresh at 1k×5k, use a COUNTIF prefilter on POAM ID (R4 F4, Gemini); per-character hash re-run per pass, buffer it (R4 F3); Raw Source memory on big files, parse clean files from binary (R4 F5, Gemini).
- Baseline host union drops the "(+N more)" marker: 1,500 hosts show 873, and 627 are silently lost (R2 M2, ChatGPT M06).
- Reserved metadata headers (SourceFile etc.) in an export break M import (ChatGPT M07). Header alias gaps (LAST OBSERVED, lowercase endpoint/line) (ChatGPT M05).
- Modern-ID rows fall back to FindingKey+host and inherit unrelated history (ChatGPT M01); the Baseline overwrites the COMP ID during migration (M02); ASCII-only upper-casing splits café/CAFÉ in old keys (M03).
- VERSION still A25G; use V25.1 LITE A26x (R5, ChatGPT). Gate snapshots MatchStatus before recalculating (R5, ChatGPT M11).

## MINOR (fix with the batch where cheap)
Date-parse digit checks (R2 m1); code-point vs UTF-16 ordering for rare characters (R2 m2, ChatGPT M09);
culture-dependent Text.Upper in new M (R2 m3); NewWindowDays "1,4" (R2 m4); a CVE prefilter (R4 F6);
an orphan Route Reconciliation row (R3); 50k Python build 202 s (R3); stale runner time estimates (R5);
SHA256SUMS missing the A25_EDGE files (R5); no False Positive / Risk Accepted disposition (R1) — **decision**.

## Checked and correct (coverage)
Encodings and file shapes broadly; '=' text; field limit; SC dates; 0–4 severity; header canonicalization
order; CVE normalization; lifecycle status computation on 5,000 fuzz rows; matching precedence equivalence
on 3,000 fuzz worlds; rc87-era key reattach; D3 Critical/High; multi-CVE; empty folder; the Windows
checkout, line endings, runner, results zip; COM formula re-apply; INDIRECT survives re-creation; no
firewall regression (R4 refuted Gemini's concern (c)); no A25 slow patterns.
