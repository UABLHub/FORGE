# FORGE Lite: adversarial inputs and test-suite gaps

Worker: adversarial. Copy: /home/claude/swarm/adversarial at 7ea9bbe. The generator is unchanged.
New test file: `tests/test_swarm_adversarial.py`, 34 tests. **32 fail, 1 passes (control case) and 1 is skipped** (the 50k case, which runs with `FORGE_ADV_VOLUME=1`). Fast-suite runtime is about 6 s and pytest exits 1.
The existing suite still passes: `pytest tests/ --ignore=tests/test_swarm_adversarial.py` gives 44 passed, exit 0.
The 50k case passes when enabled (89 s, exit 0).

Method: a 4-row Security Center vulnerability export, expected to give source_rows 4 and Vulnerability POAM 3 (two hosts share one output). Each case ran through `--static-only` (gate JSON and STATIC-FALLBACK workbook) and in process. Harness: /home/claude/swarm/adv_work/h.py and cases1.py.

## Results table

| # | Case | Outcome | Evidence (source_rows / VulnPOAM / other; expected 4 / 3) |
|---|---|---|---|
| 1 | OK cases: UTF-8 (CRLF, LF, BOM); embedded CRLF, commas and quotes; trailing delimiter; extra fields; missing Plugin, DNS or Severity column (falls back or flags); Informational / None / unknown severity; byte-identical nested duplicate (skipped); ISO, `01/01/2026`, `01-Jan-2026` dates | OK | 4 / 3 |
| 4 | **UTF-16 LE, with or without BOM** | **Silent total loss** | 15 / 0. The garbage rows all go to Source Pivot Only, and the file is listed as "Imported" |
| 5 | **cp1252 é, smart quotes, en dash** | **Silent corruption** | 4 / 4 (correct count), but the characters become U+FFFD. "café" and "cafè" then merge |
| 6 | **NUL, ESC, \x0b, \x0c in Plugin Text** | **Crash** | rc=1, openpyxl `IllegalCharacterError`. No gate JSON and no workbook |
| 8 | 100 KB Plugin Text | OK (truncated) | 4 / 3. The cell is silently cut to 32,767 characters |
| 9 | **Plugin Text over 131,072 characters** | **Silent whole-file loss** | 1 / 0. The file is marked ERROR "field larger than field limit", all 4 rows are dropped, and the gate shows nothing |
| 10 | Outputs identical for 500 characters, then different | Merge (known limit) | 4 / 3, expected 4. hostb's evidence is not shown |
| 11 | Blank lines | OK (Python) | 4 / 3. Power Query probably emits null rows (not verified) |
| 13 | **Short (ragged) row** | **Wrong output, no flag** | The row goes to a POAM with empty output and RowFlag OK |
| 15 | **Duplicate "Plugin Text" column (second one empty)** | **Silent merge** | 4 / 2. The last column wins, so the output is blank |
| 16 | "plugin text", UPPERCASE or padded headers | OK in Python. **Power Query parity risk** | 4 / 3. M `Record.Field` is case-sensitive |
| 17 | **"Plugin  Output" (double space)** | **Silent merge** | 4 / 2 |
| 18 | **"Details" or "IPv4" headers (documented aliases)** | **Silent merge and lost IP; Python and PQ differ** | 4 / 2. M accepts both names, Python accepts neither |
| 19 | **3-line admin preamble** | **Silent total loss** | 7 / 0. Every row is Source Pivot Only, and the header is taken from the preamble |
| 22 | Missing both host columns | Weak | 4 / 3. Host (IP) is empty and there is no flag |
| 25 | **Numeric severity 0–4** | **Wrong** | 0→Unknown, 1→Info, 2→Low, 3→Medium, 4→High. Tenable's scale is 0=Info … 4=Critical |
| 26 | IPv6 (`fe80::1`) | OK, not canonicalized | `fe80::1` and `FE80:0:…:1` are listed as two hosts |
| 27 | **Same host, different case** | Host listed twice | `HOSTA…; hosta…` in one row |
| 28 | **1,500 hosts sharing one output** | **Silent host loss** | Host (IP) is cut at 32,767 characters, so 852 of 1,500 hosts are shown, and EvidenceVariantKeyList keeps 226 of 1,500 keys. SourceRowCount still says 1500 |
| 29 | **Passing compliance check on 3 hosts with 2 outputs** | **Silent host loss; Python and PQ differ** | The Baseline has 1 row with only hB. hA and hC are gone, SourceRowCount is 1 and route_exceptions is 2. M keeps all three |
| 31 | **File differing by one trailing newline** | Double count | Imported_LIKELY_DUPLICATE_CONTENT, but the rows are still added: source_rows 8 and SourceRowCount 2× |
| 32 | `.xlsx`, `.zip`, `~$` lock file | Ignored silently | Absent from the manifest, so the operator never learns their export was skipped |
| 33 | Plugin Text starting with `=` | **Written as a formula** | `data_type='f'`. "=== banner ===" is an invalid formula (Excel repair prompt), and `=HYPERLINK(…)` stays live. Scanner banners can be controlled by the scanned host |
| 34 | Empty file, BOM-only file, header-only file | No crash | 0 rows. A zero-row build is not flagged as a failure |
| 36 | **First Discovered "Jan 1, 2026 08:00:00 EST" (Security Center native), "Jan 1, 2026", "01/01/2026 08:00", "1/1/2026 8:00:00 AM"** | **No due date, no flag** | SLA shows "No Due Date". The repo's own `sc_row` fixture uses this format |
| 37 | First Observed missing or garbage | No due date, **no flag** | A High finding shows "No Due Date" with RowFlag OK |
| 38 | Volume: 50,000 rows (2,500 plugins × 20 hosts) | OK, slow | 50000 / 7500. **86 s wall time, peak RSS 684 MB.** A profile shows `get_first` rebuilding a lowercased dict on every call (about 100 calls per row) and openpyxl styling each cell |

## Defects

Severity is impact on POAM correctness in prod. Confidence runs from 1 to 5. Every defect has a failing test in `tests/test_swarm_adversarial.py`, named in brackets.

**D1. Critical. One oversize Plugin Text drops the whole file silently.** [`test_plugin_text_over_csv_field_limit_does_not_drop_the_file`, `test_import_error_is_visible_in_gate_result`]
- Repro: give any row a Plugin Text over 131,072 characters. Large software-enumeration outputs can reach that.
- Expected: all rows import. Actual: `csv.Error` is caught, the manifest says ERROR, and every row in the file is lost. Gate metrics carry no import-error count, so the run looks clean.
- Fix: `csv.field_size_limit(sys.maxsize)`; add `import_errors` to metrics as a release blocker. Confidence 5.

**D2. High. Control characters crash the build.** [`test_control_character_in_plugin_text_does_not_crash_build[...]`]
- Repro: put `\x00`, `\x1b`, `\x0b` or `\x0c` in Plugin Text. Banner grabs contain ESC sequences.
- Expected: the build completes. Actual: openpyxl `IllegalCharacterError` from `clear_and_write_sheet`, rc=1, no gate JSON.
- Fix: one sanitizer for every sheet write that escapes `ILLEGAL_CHARACTERS_RE`, mirrored in M (`Text.Remove` of characters below 0x20 except tab, CR, LF). Confidence 5.

**D3. High. Scanner text beginning with `=` is written as a live formula.** [`test_plugin_text_starting_with_equals_is_stored_as_text`]
- Actual: openpyxl stores formula type `f`. An invalid formula triggers Excel's repair prompt (which can stall COM PreBake); a valid one (`=HYPERLINK`) is injection from content the scanned host controls.
- Fix: in the sanitizer, write such strings with `cell.data_type = 's'` (or `quotePrefix`). Confidence 5 for the formula type. Excel's behaviour was not run here (4).

**D4. High. Security Center's native date format gives no due date.** [`test_security_center_date_formats_give_a_due_date[...]`, `test_repo_sc_fixture_vulnerability_gets_a_due_date`]
- Repro: `First Discovered = "Jan 1, 2026 08:00:00 EST"` (the `sc_row` fixture's value), or `01/01/2026 08:00`.
- Expected: due 2026-01-22 for a High. Actual: `parse_date` slices `s[:11]` and tries 5 formats, so it returns None. DueDate is empty and SLA shows "No Due Date" on findings that are overdue.
- The mirror corpus uses ISO dates only, so parity never covered this. M `Date.From` may differ (unverified).
- Fix: add `%b %d, %Y`, `%B %d, %Y` and `%m/%d/%Y %H:%M[:%S][ %p]`, and strip a trailing timezone token. Mirror the formats in `fxParseDate` explicitly rather than relying on culture. Confidence 5 for Python, 4 that real ACAS CSVs use this format (the docs and fixture say so; a live header is still pending).

**D5. High. Compliance Baseline drops hosts when a passing check has more than one output.** [`test_compliance_baseline_keeps_every_passing_host`]
- Repro: the same check passes on hA, hB and hC, with outputs value=1, value=2 and value=1.
- Expected: hA, hB and hC all in the Baseline, SourceRowCount 3. Actual: one row with "hB (10.0.0.2)" only, SourceRowCount 1, and Route Reconciliation shows 2 ORPHAN rows.
- Cause: `merge_baseline_rows` keys on Plugin|Control|Title and overwrites `Host (IP)` with the last group. M groups by FindingKey and joins hosts, so the lanes differ and the Dev parity gate will fail on real data.
- Fix: when merging, union `Host (IP)` and EvidenceVariantKeyList and sum SourceRowCount, as the M lane does. Confidence 5 for Python, 4 for the M behaviour (read from source, not run).

**D6. High. Host lists over 32,767 characters are cut silently.** [`test_host_list_is_not_silently_truncated_at_excel_cell_limit`]
- Repro: one plugin with the same output on 1,500 hosts that have FQDNs.
- Actual: openpyxl truncates the cell, so 852 of 1,500 hosts are shown, and EvidenceVariantKeyList keeps 226 of 1,500. That breaks the evidence keys behind Manual State. SourceRowCount still says 1500. Excel's cell limit applies to the PQ lane too.
- Fix: split the row near 32,000 characters ("part n of m" in POAMRowKey) or flag it. Confidence 5.

**D7. High. An admin preamble above the header loses everything.** [`test_security_center_admin_preamble_is_skipped`]
- Repro: 3 report-title lines, then the header.
- Actual: 7 rows, all Source Pivot Only, 0 POAM rows, no error.
- Fix: in both lanes, take the first line holding at least 2 known aliases as the header; fail the import if none. Confidence 5 (behaviour), 3 (that SC exports carry a preamble).

**D8. Medium. UTF-16 exports vanish silently.** [`test_utf16_export_is_decoded`]
- Actual: decoded as UTF-8 with `errors='replace'`, giving 15 junk rows and 0 POAM rows, reported as "Imported".
- Fix: detect the UTF-16 BOM (M `Encoding=1200`); a file with zero known headers is an ERROR import. Confidence 5.

**D9. Medium. cp1252 text is corrupted and can merge rows.** [`test_cp1252_characters_are_not_replaced_or_merged`]
- Actual: é, smart quotes and dashes become U+FFFD. Two outputs that differ only in accented characters share a POAMRowKey.
- Fix: decode as strict UTF-8 and fall back to cp1252 with a manifest note (M: try 65001, fall back to 1252). Confidence 5.

**D10. Medium. A duplicate or oddly spaced output header blanks the output and merges hosts.** [`test_duplicate_output_column_does_not_blank_the_output`, `test_output_header_with_double_space_is_recognized`]
- DictReader keeps the last duplicate; M renames it `Plugin Text_1`, so the lanes differ. A double-spaced header matches in neither lane.
- Fix: normalize headers (trim, collapse spaces, casefold) at ingest in both lanes; for duplicates keep the first non-empty value and log it. Confidence 5.

**D11. Medium. Python ignores the documented "Details" and "IPv4" aliases that M accepts.** [`test_documented_details_and_ipv4_aliases_match_power_query`]
- `_rc9_base_normalize_rows_impl` lacks `'Details'` (output) and `'IPv4'` (IP), while `qry_NormalizedSource` has both. ACAS_COLUMNS.md lists Details.
- Result: rows merge and the IP is lost in Python, which is a parity break.
- Fix: one alias table that generates both lanes (the Track B direction). Confidence 5.

**D12. Medium. Python matches headers case-insensitively; M does not.** `get_first` lowercases keys, M `Record.Field` is exact, so "plugin text" or padded headers would blank fields in PQ only.
- Inside Python, `extract_cat` uses an exact `rr.get`, so a "stig severity" header gives CAT Unknown [`test_cat_column_is_case_insensitive_like_other_fields`].
- Fix: header normalization at ingest (D10) removes the issue in both lanes. Confidence 4. Not run in Excel.

**D13. Medium. The numeric severity scale is off by one.** [`test_tenable_numeric_severity_scale[...]`]
- `normalize_severity` maps 1–5. Tenable and Nessus numeric severity is 0=Info, 1=Low, 2=Medium, 3=High, 4=Critical.
- So "4" (Critical) becomes High and "1" (Low) becomes Info with no due date.
- Fix: map 0–4 in both lanes unless a real export proves 1–5. Confidence 3 (depends on numeric values appearing).

**D14. Medium. A High finding with no usable date is not flagged.** [`test_actionable_finding_without_parseable_date_is_flagged`]
- It shows "No Due Date" with RowFlag OK.
- Fix: flag "First Observed missing/unparseable" when the severity or CAT would carry an SLA. Confidence 5 for the behaviour. Whether this counts as a defect is a product decision.

**D15. Low. The 500-character key merges distinct outputs** (known, documented). [`test_outputs_differing_after_500_chars_are_not_merged`]
- Fix: key on a hash of the full normalized output. EvidenceVariantKey already uses the full text. Confidence 5.

**D16. Low. The same host in different case is counted twice.** [`test_same_host_different_case_listed_once`]
- Fix: dedupe hosts on an uppercased signature (Manual State already does `_manual_host_signature`), and canonicalize IPv6 with `ipaddress`. Confidence 5.

**D17. Low. A near-duplicate file is double-counted.** [`test_file_differing_only_by_trailing_newline_is_not_double_counted`]
- A file that differs only by trailing whitespace is flagged LIKELY_DUPLICATE but still imported, so SourceRowCount and source_rows double.
- Fix: compare bytes after stripping trailing CR/LF in both lanes. Confidence 4 (design choice).

**D18. Low. Ignored files are invisible to the operator.** [`test_ignored_non_csv_files_are_listed_in_manifest`]
- `.xlsx` and `.zip` files in the input folder never appear in the manifest.
- Fix: add a manifest row with status SKIPPED_UNSUPPORTED_TYPE. Confidence 5.

**D19. Low. Short or ragged rows are not flagged.** [`test_short_ragged_row_is_flagged`]
- Fix: compare the field count with the header in both lanes and set RowFlag. Confidence 5.

**Performance:** 50k rows take 86 s and 684 MB. Build the lowercased header map once per file, not in every `get_first` call.

## Weak tests

Tests that pass while the feature is broken. Two were confirmed by mutating the generator: with FORGE_GENERATOR pointed at a copy where Unknown CAT gets a 90-day due date, all 7 selected tests still passed.

1. `test_rules.py::test_sc_compliance_unknown_cat_has_no_due_date`: passes **because the fixture date never parses** (D4). Mutation-proven: giving Unknown CAT a 90-day SLA still passes. Use an ISO date, and add a CAT II control in the same build that must get a due date.
2. `test_rules.py::test_sc_*` (5 tests): the `sc_row` fixture uses the SC date format, and none of them asserts DueDate or SLAStatus. The SLA lane is effectively untested on the export format the product targets.
3. `test_rules.py::test_vulnerability_sla_days`: uses ISO dates only, so it passes while every real SC date fails.
4. `test_rules.py::test_no_rows_dropped`: checks only that each unique plugin ID appears somewhere, with one host per plugin. It would pass with D5 (Baseline host loss) or D6 (host truncation). Assert hosts and the SourceRowCount sum per sheet, and `route_exceptions == 0` from the gate.
5. `test_rules.py::test_cross_reference_column_present`: checks only that the header exists, not the value.
6. `test_rules.py::run_build` and `run_sc_build` (the shared helpers): always write UTF-8-BOM with clean headers and one host per output, so encoding, header variants and multi-host Baseline grouping are never exercised. They also never assert `metrics.source_rows` or `route_exceptions`. Adding `assert gate["metrics"]["route_exceptions"] == 0` to the helper would have caught D5.
7. **Source-text checks of M, not behaviour** (they pass if the string is there, even when the M is wrong or unreachable):
   - `test_a17::test_evidence_key_m_contract`
   - `test_a18::test_cat_severity_m_contract`
   - `test_a19::test_result_validation_m_contract`
   - The M half of `test_a20::test_ingest_empty_folder_and_m_contract`
   - The M asserts inside `test_cross_reference_aliases_and_seed_upgrade`, `test_manual_state_upgrade_unique_exact_ambiguous_and_hostless` (`"hasExact" in …`), `test_scanner_result_parsing_and_conflict_survives_grouping` and `test_seeded_baseline_prefers_current_raw_cross_reference`

   These are useful tripwires, but none proves parity. Only the Dev-box gate does, and its mirror corpus (ISO dates, UTF-8 BOM, canonical headers, one host per passing check) misses D4, D5 and D10–D12.
8. `test_a20::test_recursive_ingest…`: byte-identical duplicates and UTF-8 only.
9. `test_dev_gate.py`: there is no gate rule for import errors (D1).

**Recommendation for the next Dev-box run:** add an adversarial mini-corpus to the mirror: an SC-dated file, a multi-output passing check, a cp1252 file, a lower-case header file, and a file whose duplicate header is empty. That way the PQ-vs-Python parity gate exercises D4, D5 and D9–D12 for real.
