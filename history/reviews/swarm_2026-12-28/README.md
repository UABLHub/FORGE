# Review swarm, 2026-12-28 (orchestrator-worker)

Claude ran five worker agents, each in its own copy of the repo at 7ea9bbe (A23 + runner script).
Nobody merged anything directly. Claude replayed every change on the current tip, then ran the full
verification: tests, the mirror corpus, a same-day cell diff, the M syntax check and the integrity gate.

| Worker | Report | What was merged |
|---|---|---|
| Product logic (operator view) | product_logic.md | a24b: Security Center date parsing in both lanes |
| Lane parity and rules | parity_rules.md | nothing yet; 42 failing cases in pending_tests/ |
| Power Query performance | perf_m.md | a25a: field lookups no longer raise and catch errors |
| Build, gate and runner | build_gate.md | a25b: runner always zips results; COM logs kept; --com-timeout 1800 |
| Adversarial inputs | adversarial.md | nothing yet; 32 failing cases in pending_tests/ |

The test files in `pending_tests/` are renamed so pytest does not collect them. Each case is
expected to fail until its fix lands, and then moves into `tests/`.

## Ranked findings (de-duplicated across workers)

### Tier 0: wrong or lost data with no warning. Fix before real exports.
| # | Finding | Found by | Status |
|---|---|---|---|
| 1 | Security Center dates ("Jan 1, 2026 08:00:00 EST") gave no due date on any finding | product, parity, adversarial | **Fixed a24b** (M lane to be confirmed on Dev) |
| 2 | A Plugin Text over 131,072 chars drops its whole file; the manifest says ERROR, but the gate JSON has no import-error field | adversarial | open |
| 3 | NUL/ESC/\x0b/\x0c in output crashes the build (no gate JSON); output starting with `=` is written as a live formula (injection from host banners) | adversarial | open |
| 4 | A report preamble above the header, or a UTF-16 file, gives 0 POAM rows with no warning; cp1252 becomes U+FFFD, so accented variants merge | adversarial | open |
| 5 | A Critical with no Plugin ID or CVE lands only on the hidden Needs Classification sheet | product | open (decision D3) |
| 6 | Multi-CVE cells: Python keeps the list, M keeps the first CVE, so the keys differ by lane | parity H1 | open |
| 7 | Baseline: Python's last host overwrites the others, while M joins them, so hosts are lost and the lanes differ | parity H3, adversarial 4 | open |
| 8 | Provenance read from the folder path ("STIG", "ACAS") and from free-text "SQL…" tokens can misroute rows | parity H4/H5 | open |
| 9 | Host and evidence lists over 32,767 chars are cut off silently | adversarial 5 | open |
| 10 | Numeric severity read on a 1–5 scale; Tenable uses 0–4 (confidence 3/5) | parity H6, adversarial 8 | open (decision D4) |

### Tier 1: month-to-month lifecycle (needs Steven's decisions)
- A valid closure never reaches the Baseline; a refused closure is silent; the Vulnerability POAM can't be closed.
- Reopened finding: M keeps the Baseline seed, Python drops it (parity H7).
- POAM IDs renumber every month; everything shows "Open (New)"; there is no "closed this run" record.
- Prod edits to Manual State don't carry to next month's build (the companion is built from the Dev workbook).
- The Executive Summary is static; its tracker still lists the removed qry_SourcePivot, so health can never show PASS.
- An empty input folder isn't blocked; stale files merge silently; overlapping exports double SourceRowCount.

### Tier 2: gate, tests and robustness
- Gate false-PASS paths (build_gate worker): parity with no common columns, "clear" passing when every table is unreadable, and the amber CF rule not checked. To be ported onto ChatGPT's A24 gate; the worker's rewrite had 11 conflicts with it.
- Weak tests: the SC Unknown-CAT test passed only because its date never parsed; the SC tests never check DueDate.
- Header handling: duplicate empty "Plugin Text", double spaces, "Details"/"IPv4" aliases, and case sensitivity differ by lane.
- VISUALS_CF_FAILED happened on every A16/A22 build. a23 (R1C1) may fix it; a25b now copies the COM log into the results.
- Volume: 50k rows take 86 s and 684 MB in Python. The header lookup and per-cell styling are the costs.

## Confirmed consistent in both lanes
Routing thresholds, SLA days, Due Soon ≤ 5, no date for Unknown CAT, no CAT inferred from Severity,
VUL ID order, Manual State matching, Scanner Result diagnostic-only, recursive ingest with byte dedup,
and SourceRow numbering from 2.
