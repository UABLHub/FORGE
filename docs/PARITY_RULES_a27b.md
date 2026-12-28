# a27b parity rules: inputs, routing, ordering (both lanes)

Each rule below exists twice: Python in `src/forge_lite.py` (a27b block) and M in `_a27b_patch_queries`.
`tests/test_a27b_parity_emulated_m.py` ports the M back to Python and compares; `tests/test_a27b_inputs_routing.py`
checks the Python lane against the business rule. Native confirmation: `testdata/FORGE_A27B_PARITY_EDGE`.

## 1. Reading a file (qry_RawSource `A26aDecode` / `decode_source_bytes`)
1. **Encoding.** A BOM decides (UTF-8, UTF-16 LE, UTF-16 BE). Without one, a file is UTF-16 only when at least
   3 of every 4 of its first 32 byte pairs (64 bytes) have exactly one NUL on the same side; a stray NUL is a
   control character in a UTF-8 file. UTF-8 becomes Windows-1252 **only when a byte sequence is invalid UTF-8**.
   M can't ask the decoder, so it compares: U+FFFD count in the UTF-8 decode > count of literal `EF BF BD` byte
   triples (read as `ï¿½` in Windows-1252) ⇔ an invalid sequence exists. Exact: an `EF BF BD` triple always decodes
   to U+FFFD and `EF` is never a continuation byte. A literal U+FFFD therefore stays UTF-8 (ChatGPT M08).
2. **Control characters** (C0 except tab/LF/CR, U+FFFE, U+FFFF) become one space each (unchanged; M now finds them
   with `Text.PositionOfAny`, one pass, no copy).
3. **Header line.** Within the first 1,048,576 UTF-16 units and **100 lines** (was 30), the header is the line
   with the **most** header names (A26A_HEADER_PROBE); the first such line on a tie; at least 2 names. None:
   `NOHEADER`, line 1 is used as the header (R3-3). 100 lines covers every SC/Nessus preamble seen; a file
   beyond that is still visible (NOHEADER, its rows go to Needs Classification by rule 3.2).
4. **ImportStatus** (every Raw Source row of the file, and `RowImportStatus` in the Python manifest):
   `Imported` or `Imported_` + tokens joined by `_`, in this order:
   `CP1252` | `UTF16LE` | `UTF16BE`, `HEADERLINE<n>`, `NOHEADER`, `NOIDCOLUMN`, `NOROWS`.
   - `NOIDCOLUMN`: a header was found but none of its cells is a Plugin ID, CVE, control-reference or
     application-ID alias (`A27B_ID_HEADER_CELLS`).
   - `NOROWS`: no data rows. The file keeps **one placeholder row**: SourceFile, SourcePath, ImportStatus,
     ImportError `No data rows`, SourceRow 1 (as an ERROR row). It has no finding content, so it routes to
     Source Pivot Only (rule 3.0). A zero-byte file is `Imported_NOHEADER_NOROWS`.
   - `ERROR` unchanged (file unreadable / Csv.Document failed).
5. **Clean files are parsed from the binary** (R4 F5): when the header is on line 1 and no control character
   was found, `Csv.Document(body, [Encoding = 65001 | 1200 | 1201 | 1252])` (BOM skipped); else the cleaned
   text. Same cells: in both paths the CSV parser reads exactly the decoded text.
6. **Reserved headers** (ChatGPT M07). An export column whose header, trimmed, whitespace-collapsed and ASCII
   lower-cased, is `sourcefile`, `sourcepath`, `sourcerow`, `importstatus`, `importerror`, or starts with `__`,
   is renamed `<header> (export)` (after Power Query's duplicate naming). Its data is kept; FORGE's own
   metadata columns are never spoofed (an export's `SourceFile = STIG_x.csv` no longer makes a row Compliance).

## 2. Header names (qry_NormalizedSource schema step / `_a26b_canonical_row`)
1. **Registry** (ChatGPT M05): every name either lane looks up is canonical, so M's exact field lookup after the
   rename accepts what Python's case-insensitive `get_first` accepts. Added: Endpoint, Line Number,
   Last Observed, Last Seen, Last Found, Last Discovered.
2. **Precedence contract** (ChatGPT B05). Headers that resolve to one canonical name merge first-non-empty in
   this order, **never in column order**: (a) copy number: the name itself (0) before `.1`/`_1`, then `_2`…;
   (b) the exact canonical spelling before other spellings; (c) ordinal (UTF-16) name. Because the order depends
   on names only, M (which resolves after `Table.Combine`) equals Python (per file): a file's missing columns are
   null in the combined table and are skipped like empty values. Behaviour change: in one file with
   `PLUGIN OUTPUT, Plugin Output`, `Plugin Output` now wins (was the first column).

## 3. Routing: the D3 decision table (`_a26b_unclassified_reroute` / qry_NormalizedSource family)
0. A row with **no finding content** (every field other than SourceFile, SourcePath, SourceRow, ImportStatus,
   ImportError is blank: blank CSV line, NOROWS placeholder, ERROR row) → Source Pivot Only,
   RouteReason `No finding content (blank row or import placeholder)`. (It used to become a Compliance POAM
   row when the file name said STIG.)
1. Plugin ID or CVE present, or the row is identified Compliance or Application → its own route (unchanged).
2. No Plugin ID and no CVE (family Vulnerability, Unknown or Informational), **Critical/High** → Vulnerability
   POAM, FindingType `Unclassified`, Flags `Unclassified – no Plugin ID`, severity due date (D3).
3. No Plugin ID and no CVE, **Medium/Low/Info/Unknown** → Needs Classification, RouteConfidence Low,
   RouteReason `No Plugin ID or CVE and severity below High: Needs Classification (D3)` (rows already Unknown keep
   their own reason). Fixes R1 M2 (vulnerability-scanner Medium on the POAM as VUL-NOREF) and ChatGPT B06.

## 4. Text cuts and joins
1. **Cut guards** (R2 B1): fxNormOutput (500 units), fxMakeFindingKey (180), fxCapText (k0) step back one unit
   when units n-1, n are one surrogate pair. M reads `Text.ToBinary(Text.Range(x, n-1, 2), TextEncoding.Unicode)`
   and tests the high byte of the first unit (D8–DB); it never calls Character.ToNumber (an error on a lone half).
   A lone half encodes as U+FFFD (or errors → false): no split, as Python. Python is unchanged.
2. **Split joins** (R2 M2, ChatGPT M06): fxSplitJoin / `_a26b_split_join` (Baseline Host (IP), Baseline
   EvidenceVariantKeyList, POAM Flags) sum the N of every `... (+N more)` part into one final marker and join with
   fxJoinCappedPlus / `join_capped_extra` (never over 32,767 units). N counts entries hidden by each source list,
   so an entry hidden in two lists counts twice (an upper bound, stated). An evidence key longer than the cell limit
   leaves `... (+1 more)`, never an empty list.

## 5. Ordering, case, numbers
1. **Ordinal = UTF-16 code units, everywhere** (R2 m2, ChatGPT M09). M `Comparer.Ordinal`; Python
   `key=_a27b_u16key` (`s.encode('utf-16-be','surrogatepass')`) in POAM host/evidence joins, split joins, the CVE
   list and the Vulnerability POAM row order (`_lite_vuln_ordered`). Code-point order differs only between
   U+E000–U+FFFF and non-BMP characters. (assign_stable_poam_ids already used it.)
2. **Upper case** (R2 m3): every one-argument `Text.Upper(x)` outside F1's functions is `Text.Upper(x, "en-US")`
   (`a27b_culture_free_upper`), so a tr-TR Windows user gets the same keys and statuses. Key text itself stays
   ASCII-only upper (fxAsciiUpper / `_a26b_ascii_upper`). F1's functions are listed in `A27B_F1_OWNED_QUERIES`.
3. **Dates** (R2 m1): date parts are ASCII digits only in both lanes (`12/28/2026.`, `1e1/2/2026`, `+12/…` are not
   dates: “Rejected: ClosureDate is not a date” in both lanes).
4. **NewWindowDays** (R2 m4): ASCII digits, optionally `.` and zeros (`30`, `30.0`), 0–3650; anything else
   (`1,4`, `1e1`, `2.5`, `+7`) is the default 35.
5. **CVE prefilter** (R4 F6): text without `cve-` (any ASCII case) has no CVE token; skipping the tokenizer never
   changes the list (proved against the full tokenizing port).

## 6. Route Reconciliation (R3-4)
A Compliance Baseline row merges every passing POAMRowKey of one FindingKey, so a source row expected on the
Baseline is also found there by its FindingKey. The second output of a check passing with two outputs is PASS,
not ORPHAN. Rows expected elsewhere still match by POAMRowKey only (no false MULTI-ROUTE).

## 7. Decision: café / CAFÉ (ChatGPT M03) — a legacy reattach note is needed
A25G and earlier built POAMRowKey with full Unicode upper case (M `Text.Upper`); RC1/RC2 use ASCII-only upper
case. For a Manual State row copied from A25G whose Plugin Output had a non-ASCII lower-case letter (é, ü, ñ,
Cyrillic, Greek…) the old POAMRowKey (`…CAFÉ…`) is never produced again (`…CAFé…`). Such a row still reattaches
through the finding + host rule (same FindingKey, same host set). When the host set also changed it shows
`No longer detected` although the finding is on the POAM. No code change: ASCII-only is the culture-free rule
both lanes can match, and changing it again would orphan every RC1-era key. Runbook text requested from F1
(see the a27b report). How to spot the rows: MatchStatus `No longer detected` and the old POAMRowKey contains a
character outside A–Z after `|POAM|`.
