# Swarm worker report: business rules and Python-vs-M parity (FORGE V25.1 LITE A23, 7ea9bbe)

Copy: `/home/claude/swarm/parity_rules`. M came from `build_pq_queries(PureWindowsPath(r'C:\ACAS\Run01'), None)` (47 queries). Generator not changed.
**PY** = the real Python lane, run directly. **EMUL** = a Python port of the generated M function. Each port first checks that the M text it copies is still in the generated query. EMUL results are reasoning, not native-Excel proof.

Why A22 parity passed: the mirror corpus has only ISO `YYYY-MM-DD` dates in a column named `First Observed`, one CVE per row, ASCII text, title-case headers, a `Scanner`/`Scan Type` hint on every row, one output per compliance control, and no Info, seed, Manual State or Justification. Every finding below sits outside that envelope.

**Consistent in both lanes:** Info/Low → Baseline, Medium/High/Critical → POAM. A Status-vs-severity conflict routes to the POAM. SLA days, Due Soon ≤ 5, and no date for Info or Unknown CAT. CAT is never inferred from Severity. The VUL POAM ID sort. Manual State exact match, then the unique FindingKey + host-set fallback. Scanner Result never changes routing. Recursive ingest, exact-byte dedup, SourceRow from 2.

## Findings

### HIGH

**H1. A multi-CVE `CVE` cell gives different CVE, FindingKey and POAMRowKey in each lane.** Rule: POAM row identity.
- PY keeps the raw cell, case included. `"cve-2021-1111, CVE-2021-2222"` ends up in CVE and in the FindingKey.
- M (`fxFirstCVE`) keeps only the first CVE, upper-cased: `CVE-2021-1111`.
- Security Center's CVE column is a comma list for most patch plugins. Real data would break parity on most vulnerability rows, and Manual State keys would not cross lanes.
- In PY, the key also changes whenever Tenable adds a CVE to a plugin.
- Evidence: `test_multi_cve_column_same_cve_and_key_in_both_lanes` (PY + EMUL).
- Fix: both lanes store the normalized CVE list (upper, deduped, sorted, "; ") for display. The vulnerability FindingKey reference is the Plugin ID, not the CVE.
- Confidence 4.

**H2. Security Center date formats get no DueDate.** Rule: SLA.
- PY `parse_date()` tries fixed formats on `s[:11]`. It returns None for `Jan 1, 2026 08:00:00 EST` (the SC "First Discovered" style), `01/01/2026 08:00:00` and `1/1/2026 8:00 AM`. Every row would show "No Due Date".
- M `Date.From`/`Date.FromText` uses the machine culture. I could not confirm how it handles a trailing "EST". `01/05/2026` is 5 January on en-US and 1 May on en-GB.
- Evidence: `test_first_discovered_formats_give_due_date[...]` ×3 (PY) and `test_m_date_parse_is_culture_explicit` (M static).
- Fix: one explicit parser in both lanes. Accept ISO, `M/D/YYYY[ h:mm[:ss][ AM/PM]]` and `Mon D, YYYY HH:MM:SS TZ`, and drop the time zone. In M, use `Date.FromText(x, [Format=..., Culture="en-US"])` on each pattern in turn. Add a corpus file in SC format.
- Confidence: PY 5, M 2.

**H3. The PY Baseline drops hosts, and the two lanes build different Baseline rows.** Rule: per-host output; parity.
- PY `merge_baseline_rows` merges by Plugin|Control|Title. The last row overwrites Host (IP), Plugin Output, POAMRowKey, EvidenceVariantKeyList and SourceRowCount.
- So when two hosts pass with different output (`Value=1` on h1, `Value=2` on h2), PY keeps one row with h2 only. Host h1 is gone.
- M groups by FindingKey and joins hosts: one row, "h1; h2", SourceRowCount 2. Neither lane keeps a row per output.
- Evidence: `test_baseline_keeps_every_passing_host_python` (PY) and `test_baseline_rows_same_in_both_lanes` (PY vs EMUL).
- Fix: build the Baseline from the same grouping as the POAM, (FindingKey, POAMRowKey), in both lanes. If one row per control is wanted, join hosts, outputs and evidence lists, and sum SourceRowCount, in both lanes.
- Confidence: PY 5, M 4.

**H4. In M, the word "SQL" counts as a Control Reference and turns a vulnerability row into Compliance.**
- `fxValidControlReference` accepts any token that starts with `SQL` (or `SRG-`, `SV-`, or `O…C-`). PY requires `SQL\d+`.
- `fxDetectProvenance` calls `fxParseControlReference`, which also scans Plugin Output, Synopsis and Description. PY provenance reads only the control fields and Cross References.
- Real SC exports have no Scanner or Scan Type column. So an SC row whose text says "Microsoft SQL Server" gets M provenance Compliance and family Compliance, and can land in the Compliance POAM or the Baseline. PY routes it to the Vulnerability POAM.
- Evidence: `test_word_sql_is_not_a_control_reference` (EMUL).
- Fix: one token grammar in both lanes (the PY regexes). Provenance should not read free text.
- Confidence 4.

**H5. The folder or file name decides the family, in both lanes.**
- Provenance hints are matched as substrings of SourceFile + SourcePath: STIG, SCC, SCAP, COMPLIANCE, ACAS, …
- A Tenable vulnerability export saved under `C:\Users\isso\STIG_Work\` is classified Compliance in PY (verified). M uses the same list.
- That vulnerability then routes as compliance, and with CAT Unknown its High finding gets no DueDate.
- `ACAS` in the input path labels every unhinted row "Vulnerability Scanner", compliance rows included. The default folder `C:\ACAS\...` does this. `SCC` also matches `SCCM`.
- Evidence: `test_install_folder_name_does_not_change_family` (PY).
- Fix: take hints from columns only (Family / Plugin Family, Scan Type, Policy). Use the file name at most, never SourcePath. Put the hints on word boundaries.
- Confidence 5.

**H6. Severity aliases: "None" and the numeric scale.** Rule: routing and SLA.
- Both lanes map `None` and `0` to Unknown. Nessus CSV writes `Risk = None` for informational and PASSED rows, so a passed compliance check routes to the POAM (NeedsReview) instead of the Baseline.
- Numbers map on a 1–5 scale (5 Critical, 4 High … 1 Info). The Tenable SC severity id is 0–4 (0 Info … 4 Critical), so every numeric value lands one level low. A 2 (Medium) becomes Low and goes to the Baseline.
- Evidence: `test_severity_none_is_info` and `test_severity_numeric_tenable_scale[0..4]` (PY; M is identical).
- Fix: `None` → Info. Choose the numeric scale explicitly (Tenable 0–4 for ACAS), or treat a bare number as Unknown and flag it.
- Confidence: 4 for None, 3 for numbers (Qualys uses 1–5).

**H7. The M Baseline keeps a seed whose finding has reopened (known divergence).**
- PY `make_tables_lite` removes a seed whose CTRL|PLUGIN identity is open in the Compliance POAM.
- `qry_ComplianceBaseline` combines seed + current with no such filter. The finding then shows in both the POAM and the Baseline (MULTI-ROUTE).
- Evidence: `test_reopened_seed_not_in_baseline_m` (the PY half passes, the EMUL half fails).
- Fix: in M, anti-join the seed against the open Compliance POAM's identity. Use `Table.NestedJoin … JoinKind.LeftAnti` on a slim key list from `qry_NormalizedSource` (route = Compliance POAM and status ≠ Closed), not on the loaded table.
- Confidence 4.

### MEDIUM

**M1. CVE found only in Plugin Output.**
- M's CVE fallback also scans Plugin Output; PY's does not.
- An Info row from a vulnerability scanner whose output names a CVE becomes Vulnerability (Vulnerability POAM) in M, and Informational in PY.
- `test_cve_only_in_plugin_output_same_in_both_lanes`. Confidence 4.

**M2. CVE token punctuation.**
- From `"(CVE-2021-1234)."`, M takes `CVE-2021-1234).`; PY's regex takes `CVE-2021-1234`.
- `test_cve_from_text_has_no_trailing_punctuation`. Fix: port `\bCVE-\d{4}-\d{4,8}\b` to M. Confidence 4.

**M3. Which Control Reference wins.**
- PY picks by pattern priority within each field (CCI before V-). M picks the first valid token in text order.
- For `"Checked V-123456 per CCI-000366"`: PY gives CCI-000366, M gives V-123456. This changes the FindingKey and the Baseline identity.
- `test_control_reference_choice_same_in_both_lanes`. Confidence 4.

**M4. Header matching.**
- PY `get_first` lower-cases and trims header names. M `Record.Field` is exact.
- Given a `severity ` header, PY reads High and M reads Unknown. PY is also inconsistent with itself: `extract_cat` and `_row_signature` use exact `rr.get`.
- `test_header_lookup_case_and_whitespace_same_in_both_lanes`.
- Fix: normalize headers once at ingest (trim, canonical case from an alias map) in both lanes. Confidence 5.

**M5. Output-key normalization outside ASCII.**
- PY `norm_output`: `\s` covers all Unicode space (NBSP, VT, FF, em space), `upper()` turns ß into SS, and the cap is 500 code points.
- M: collapses only space, CR, LF and tab; .NET upper leaves ß alone; the cap is 500 UTF-16 units, so an emoji is cut.
- The POAMRowKey differs, so the exact Manual State match fails across lanes.
- `test_poam_output_key_same_in_both_lanes[...]` ×6 (EMUL).
- Fix: use the ASCII-only normalization of `evidence_key` (a17) for the POAMRowKey too.
- Confidence 4 (3 on .NET casing details).

**M6. Host and evidence list order.**
- PY `aggregate` uses `sorted(set(...))`. M `fxHostIPJoin` and `fxTextJoin` keep distinct values in arrival order.
- They agree only when the source is already sorted, as the mirror corpus is.
- `test_host_list_order_same_in_both_lanes` and `test_evidence_list_order_same_in_both_lanes`.
- Fix: `List.Sort(..., Comparer.Ordinal)` in M. Confidence 4.

**M7. Conflict flags.**
- Rule: conflicts are flagged. A Low compliance row whose Status is FAILED routes to the POAM in both lanes, but PY leaves RowFlag OK and FlagReason empty. M sets WARNING "Compliance result/severity conflict".
- Separately, PY joins all reasons with `; `, while M keeps only the first, in a different order.
- Visible on Normalized Source, which the 780-row parity check did not compare.
- `test_compliance_result_conflict_is_flagged_python` and `test_flag_reason_same_in_both_lanes`. Confidence 5.

**M8. Justification.**
- PY runs `normalize_justification` (`fp` → False Positive). M copies the raw text. Visible in the Compliance POAM's Justification column.
- `test_justification_same_in_both_lanes` ×2. Confidence 5.

**M9. A manual closure never reaches the Baseline (known).**
- In both lanes, a Compliance Manual State row with Closed + justification + evidence sets Status Closed, but the row stays in the Compliance POAM. The POAM filter runs before the overlay.
- `test_manual_closure_moves_compliance_row_to_baseline` (PY; M has the same structure). Confidence 5.

**M10. The 500-character POAMRowKey cap (known).**
- Two outputs that agree for 500 characters share one row in both lanes, which breaks the per-host-output rule.
- `test_outputs_differing_after_500_chars_get_separate_rows`.
- Fix: key on the full normalized output, or on a deterministic digest of it. a17's EvidenceVariantKey already holds the full text. Confidence 5.

**M11. COMP and APP POAM IDs.**
- Only VUL IDs are sorted (weight, Plugin ID, POAMRowKey). COMP and APP IDs follow source order.
- In M, the COMP index is added after `fxOverlayManualState`, which runs `Table.NestedJoin`, and NestedJoin does not promise to keep row order. With Manual State present, COMP IDs can differ between the lanes.
- `test_compliance_poam_ids_follow_severity_order`. Confidence 3: whether the rule covers COMP and APP needs your call.

**M12. Vulnerability Repository carry exists only in M.**
- `qry_VulnerabilityPOAM` joins `tblVulnerabilityRepository` by FindingKey. That fills AssignedTo, Milestones, TargetCompletion and Admin Comments on every output row of a finding. PY has no such step.
- It is harmless only while the table is empty, and it bypasses the exact-POAMRowKey rule.
- `test_vulnerability_repository_not_carried_only_in_m`. Fix: remove it from Lite (it is already a to-do). Confidence 4.

### LOW

**L1. Alias lists differ.**
- M has aliases PY lacks: `Date` (SLA start), `IPv4`, `Details` (output), `Port_Number`, `Transport Protocol`, `State` (status), `Title` (title).
- M's synopsis also falls back to `Description` and `Finding Details`, which feed the FindingKey title.
- `test_alias_lists_same_in_both_lanes[Date|IPv4]`. Fix: one alias table that generates both lanes. Confidence 5.

**L2. CAT sources go beyond the rule (both lanes).**
- Tier 3 also reads Description, Synopsis, Plugin Name, Check Text, Rule Title and Requirement. Tier 1 accepts a bare 1, 2 or 3 in generic `Category` and `Classification` columns.
- `extract_cat({'Description': 'Applies to CAT II systems'})` gives CAT II.
- `test_cat_never_from_description_or_titles`. Fix: limit to STIG Severity, CAT, CAT Level, Cross References, and the per-host output. Confidence 5.

**L3. Scanner Result.**
- PY `splitlines()` also breaks lines at FF, U+2028 and similar, and `split()` treats NBSP as a separator. M `Lines.FromText` and the split on space/tab do not.
- `test_scanner_result_same_in_both_lanes` ×3 (EMUL; confidence 3).
- Separately, real SC compliance Plugin Text may carry `[FAILED]` or `<cm:compliance-result>` rather than a `Result:` line, so the column may always read NOT_PRESENT. Check against a real export. Confidence 2.

**L4. Ingest corner cases (not tested; no faithful emulation).**
- Python `csv.DictReader` skips blank lines. `Csv.Document` probably emits an empty row, which would shift SourceRow and the Raw Source count.
- With duplicate headers, DictReader keeps the last value; PromoteHeaders renames the copies (`Name_1`) and keeps the first.
- Confidence 2.

**L5. `normalize_plugin_id` suffix.**
- PY strips `_V<digits>` at the end. M strips from the *first* `_V`, and only if everything after it is digits. `X_V1A_V2` differs between lanes. Confidence 4, rare.

## Tests added

`tests/test_swarm_parity.py`: 42 test cases. **All 42 fail as intended.** The 44 existing tests still pass (`pytest -q tests/ --ignore=tests/test_swarm_parity.py` → 44 passed).

| Test | Finding | Evidence |
|---|---|---|
| test_multi_cve_column_same_cve_and_key_in_both_lanes | H1 | PY+EMUL |
| test_first_discovered_formats_give_due_date ×3 | H2 | PY |
| test_m_date_parse_is_culture_explicit | H2/M13 | M static |
| test_baseline_keeps_every_passing_host_python | H3 | PY |
| test_baseline_rows_same_in_both_lanes | H3 | PY+EMUL |
| test_word_sql_is_not_a_control_reference | H4 | EMUL |
| test_install_folder_name_does_not_change_family | H5 | PY |
| test_severity_none_is_info; test_severity_numeric_tenable_scale ×5 | H6 | PY |
| test_reopened_seed_not_in_baseline_m | H7 | EMUL |
| test_cve_only_in_plugin_output_same_in_both_lanes | M1 | PY+EMUL |
| test_cve_from_text_has_no_trailing_punctuation | M2 | EMUL |
| test_control_reference_choice_same_in_both_lanes | M3 | PY+EMUL |
| test_header_lookup_case_and_whitespace_same_in_both_lanes | M4 | PY+EMUL |
| test_poam_output_key_same_in_both_lanes ×6 | M5 | EMUL |
| test_host_list_order / test_evidence_list_order | M6 | PY+EMUL |
| test_compliance_result_conflict_is_flagged_python; test_flag_reason_same_in_both_lanes | M7 | PY |
| test_justification_same_in_both_lanes ×2 | M8 | PY+EMUL |
| test_manual_closure_moves_compliance_row_to_baseline | M9 | PY |
| test_outputs_differing_after_500_chars_get_separate_rows | M10 | PY |
| test_compliance_poam_ids_follow_severity_order | M11 | PY + M static |
| test_vulnerability_repository_not_carried_only_in_m | M12 | M static |
| test_alias_lists_same_in_both_lanes ×2 | L1 | PY+EMUL |
| test_cat_never_from_description_or_titles | L2 | PY |
| test_scanner_result_same_in_both_lanes ×3 | L3 | EMUL |

M13 (culture-dependent `fxParseDate`) is part of H2. **Suggested next step:** add a second Dev-box fixture covering H1–H6 and M5–M6 (SC headers without Scanner, SC date format, multi-CVE, Unicode output, unsorted hosts, a reopened seed, a Manual State row). Native M behaviour can then replace EMUL for these cases.
