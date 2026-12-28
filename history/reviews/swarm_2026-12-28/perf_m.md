# FORGE Lite A23: Power Query refresh performance (worker perf_m)

Copy: /home/claude/swarm/perf_m (from 7ea9bbe, V25.1 LITE A23). M dumped with
`build_pq_queries(PureWindowsPath(r'C:\ACAS\Run01'), None)`. I cannot run Power Query here, so
every timing estimate below is reasoned from M semantics and the A22 dev-box numbers. Each one
has a confidence rating (1 = guess, 5 = near certain).

## Reading the A22 numbers

Mirror corpus: 24 CSVs. The union of their headers is 29 columns. Plugin Output and every other
text column is under 200 characters, so this corpus has no large text to scan.

Each downstream query re-evaluates qry_NormalizedSource. Two of them return **0 rows** and still
take 48 s (NeedsClassification) and 52 s (ApplicationPOAM). Table.Buffer forces every scalar cell
of Normalized, so the cost of one evaluation of Normalized (T_norm) is about **45–50 s**. In units
of T_norm, the tables cost: NeedsClass 1.0, App 1.1, Comp 1.9, Baseline 1.9, Vuln 4.2,
RouteRecon 5.8. The non-Normalized work in each downstream query is small: groups of 560/123/97
rows, a sort of 560 rows, and an empty Manual State. So the total is roughly
**k × T_norm (k ≈ 16 without the Normalized load) + 389 s for the Normalized load itself**.
There are two levers: make T_norm smaller, and evaluate Normalized fewer times.

The 389 s Normalized load (about 8 × T_norm) is **not explained** by its M, which only references
qry_RawSource. Raw Source writes the same 10,923 rows in 7.6 s, so writing to the sheet is not the
cause either. Whatever the cause, nothing reads tblNormalizedSource, so not loading it removes the
cost.

## Findings

### F1. HIGH: about 230 caught M errors per source row in qry_NormalizedSource
Evidence: `fxFirstField` is
`vals = List.Transform(names, each try Record.Field(r, _) otherwise null)`. `fxRecordFieldOrDefault`
is `val = try Record.Field(r, fieldName) otherwise defaultOut`. `fxInferRemediation` has three
inline `Safe(try Record.Field(r,_) otherwise "")`. I counted the alias lists against the 29-column
header:

- Make in qry_NormalizedSource: 188 lookups, 156 of them missing.
- fxDetectProvenance: 49 lookups, 35 missing.
- fxParseControlReference: 17 lookups, 12 missing.
- fxExtractCAT tiers: 32 lookups, 25 missing.
- fxInferRemediation: 48 lookups, 42 missing.

That is about 230–270 raised-and-caught errors per row, or about **2.5–3 million per evaluation**
of Normalized, repeated k times per refresh. In the Mashup engine an M error is a .NET exception,
and deep evaluation stacks make each throw and catch expensive (tens of µs). The other big
per-row cost is the number of M function calls (~60 fxFirstField calls per row, each running
several lambdas).
Fix: `Record.FieldOrDefault` (patch a24). The output is identical.
Confidence: 5 that the errors happen; 3 that they are the largest part of T_norm.

### F2. HIGH: qry_NormalizedSource is loaded but nothing reads the table (389 s)
Evidence: no query has `Name="tblNormalizedSource"`. All consumers use `Src = qry_NormalizedSource`.
The only other reader is an Executive Summary tracker formula, `ROWS(tblNormalizedSource[#All])`.
Fix: make it connection-only (patch a25). Confidence 4 that this saves about 389 s.

### F3. HIGH: qry_RouteReconciliation re-evaluates the whole pipeline (278 s)
Evidence: it references `qry_NormalizedSource` and **all four** output queries (`V`, `C`, `A`, `B`
steps). It costs about 5.8 × T_norm.
Fix options, ranked:
- (a) Connection-only in prod, and move the check to the Dev gate. The gate already compares
  every POAM and Baseline row with the Python lane, which is a stronger check. Saves about 278 s
  (confidence 4).
  Caveat: the static lane writes the Python-lane reconciliation rows into tblRouteReconciliation
  (line ~2992). If the query is no longer loaded, those prebaked rows would go stale after the
  first prod refresh, so they must be replaced with a note, as a25 does for Normalized.
  The Executive Summary "Route Exceptions" KPI is computed in Python. It is already
  "OMITTED_TEMPORARY" for M.
- (b) Keep it loaded. After a24 it would cost about 5.8 × the new T_norm.

I did not patch this, because removing a visible QA table is a product decision.

### F4. MEDIUM: the downstream queries pull Normalized more than once (Vuln ≈ 4×, Comp/Baseline ≈ 2×)
Evidence: with privacy levels on, a cross-query reference becomes a `Value.Firewall(...)`
partition call (Microsoft, "Behind the scenes of the Data Privacy Firewall"). That document does
not say whether a partition is evaluated again each time its result is enumerated.

- qry_VulnerabilityPOAM enumerates the grouped stream through `Table.NestedJoin` +
  `ExpandTableColumn` (step `Joined`/`Expanded`), `fxResolveManualMatches(RenamedCarry, …)` and
  `fxOverlayManualState(RenamedCarry, …)`. None of these steps is buffered.
- qry_CompliancePOAM passes `Grouped` to both `fxResolveManualMatches` and `Resolved`.
- qry_ComplianceBaseline uses CurrentGrouped once, but it groups twice.

Fix: buffer the small post-group table inside each consumer, for example
`Grouped = Table.Buffer(Table.Group(…))`. The output is identical, and 560/123/97 rows cost
little memory. If repeated enumeration is the mechanism, this could save 2–3 × T_norm on Vuln
and about 1 × T_norm each on Comp and Baseline.
Confidence: 2 on the benefit (needs one dev-box measurement), 5 on identical output.

### F5. MEDIUM: Raw ingest runs again inside every Normalized evaluation
Evidence: qry_NormalizedSource starts with `Records = Table.ToRecords(Src)` over qry_RawSource,
which runs Folder.Files, Binary.Buffer, List.Accumulate dedup and Csv.Document every time. This
adds about k × (a few seconds). The rules allow no staging table, so the only fix is a smaller k
(F2–F4).
Confidence 3.

### F6. LOW: per-row text work in Normalized that can be cheaper with identical output
- `fxExtractCAT` and `fxNormalizeCAT`, step `Bounded`: a `List.Accumulate` over 20 characters runs
  `Text.Replace` on every non-empty tier value (Plugin Output, Description, Synopsis, Plugin
  Name, Cross References on vulnerability rows, because they have no CAT). Then it splits on
  spaces. `Text.SplitAny(Raw, delims & " ")` plus dropping the empty parts gives the same tokens
  in one pass.
- `fxDetectProvenance`, step `HasAny`: runs `Text.Upper(_)` on 57 hint constants on every row, but
  the constants are already upper case.
- `fxValidControlReference`, steps `hits`/`out`: `List.Count(hits) > 0` checks every token after
  the first hit is found. `List.First(List.Select(parts, IsValid), "")` stops at the first hit.
  Rows with no hit gain nothing.
- `allText` (`Record.FieldValues` + `Text.Combine` + `Text.Upper`, 3000 characters) runs on every
  row. Only `dbFlag`/`dbEngine` use it. It is cheap on this corpus.
- `fxMakeEvidenceVariantKey`: 26 `Text.Replace` calls for an ASCII-only upper-case. This is
  deliberate (parity with Python). Leave it.

Estimated savings on this corpus: 5–10 % of T_norm. Confidence 2. Do these only after a24 has
been measured.

### F7. LOW: the Executive Summary PQ tracker always reports CHECK PQ
Evidence: row 48 still tracks `qry_SourcePivot` / `tblSourcePivot`. That query was removed (see
the comment in build_pq_queries), so E48 is always "CHECK PQ" and `H45` (Overall PQ Health) can
never say PASS. This is a known pre-existing problem. Fix: drop the row, and the
`COUNTIF(E46:E53…)` range moves. I did not change it.

### F8. INFO: what blocks a structural rewrite of Normalized (STATUS option 2)
A column-wise Make would resolve each alias list once per table (`List.Intersect({aliases,
Table.ColumnNames(Src)})`) instead of once per row. That removes most of the per-row lambda
calls as well as the errors. Every helper (fxDetectProvenance, fxInferRemediation, fxExtractCAT,
fxParseControlReference) would need a column-list parameter, about 60 call sites in all.
Expected gain beyond a24: perhaps a further 30–50 % of T_norm. Confidence 2. Risk: parity drift.
Do this only if a24 + a25 + F4 are still over budget.

## Ranked rewrites

| # | Rewrite | Est. saving vs 1158 s | Risk | Confidence |
|---|---|---|---|---|
| 1 | a24 Record.FieldOrDefault (F1) | 300–800 s (scales with k·T_norm) | very low, identical output | 3 |
| 2 | a25 Normalized connection-only (F2) | ~389 s | low; lose browsable normalized rows | 4 |
| 3 | RouteReconciliation connection-only (F3a) | ~278 s before a24, ~5.8 × new T_norm after | product decision; stale-prebake caveat | 4 |
| 4 | Buffer the grouped table in Vuln/Comp/Baseline (F4) | 0–4 × T_norm | very low | 2 |
| 5 | Per-row text micro-rewrites (F6) | 5–10 % of T_norm | low | 2 |
| 6 | Column-wise Normalized (F8) | 30–50 % of the remaining T_norm | medium (parity) | 2 |

1 + 2 + 3 together: about (1158 − 389 − 278) × (0.2–0.6) ≈ **100–300 s**, compared with about
770 s (STATUS's "~8 min") from connection-only alone.

### Key M, before and after

Rewrite 1 (fxFirstField; the other two lookups change the same way):
```
before: vals = List.Transform(names, each try Record.Field(r, _) otherwise null),
after:  vals = List.Transform(names, each try Record.FieldOrDefault(r, _, null) otherwise null),
before: val = try Record.Field(r, fieldName) otherwise defaultOut,
after:  val = try Record.FieldOrDefault(r, fieldName, defaultOut) otherwise defaultOut,
before: Safe(try Record.Field(r,_) otherwise "")        (x3 in fxInferRemediation)
after:  Safe(try Record.FieldOrDefault(r,_,"") otherwise "")
```
The output is identical:

- A missing field gives the default. Before, it raised and was caught; now it is a plain lookup.
- A field that holds null still goes through the existing null→default path in
  fxRecordFieldOrDefault, and is still dropped in fxFirstField.
- A field whose value is an error still hits the outer `try`. Raw Source fields are all text or
  numbers, so this case never happens there.

Rewrite 4 (qry_VulnerabilityPOAM; Comp `Grouped0` and Baseline `CurrentGrouped` change the same way):
```
before: Grouped = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{ ... }),
after:  Grouped = Table.Buffer(Table.Group(Filtered,{"FindingKey","POAMRowKey"},{ ... })),
```

Rewrite 6, the sketch for F6 Bounded:
```
before: Step3 = List.Accumulate(Text.ToList("#|:-,;.()[]/\..."), Raw, (state,ch) => Text.Replace(state,ch," ")),
        Collapsed = " " & Text.Combine(List.Select(Text.Split(Step3, " "), each _ <> ""), " ") & " ",
after:  Collapsed = " " & Text.Combine(List.Select(Text.SplitAny(Raw, "#|:-,;.()[]/\... "), each _ <> ""), " ") & " ",
```

### What connection-only breaks, checked in code
- **Generator:** `LITE_OUTPUT_LOADS` drives binding (line ~1309), the sync refresh,
  `validate_native_pq_package` and the integrity gate's `required_queries_present` and
  `no_query_reads_a_loaded_output_table`. Removing an entry is safe. The query is still embedded
  as connection-only.
- **Static lane:** line ~2462 writes a 1-row Note table named tblNormalizedSource. The Executive
  Summary tracker row 47 (`ROWS(tblNormalizedSource[#All])-1`) would then count the note and say
  LOADED, so a25 rewrites that row to CONNECTION ONLY.
- **Gate:** tools/dev_workflow_gate.py `ORDER` and `EXPECTED_FROM_METRICS` both list
  qry_NormalizedSource, and a25 removes it from both. `verdict` uses `len(ORDER)` and ignores
  extra expected keys. tests/test_dev_gate.py still passes.
- **VBA (.xlsm only; PROD has none):** Clear and Sanitize call `DeleteTableRows "Normalized Source"`.
  On the note table that deletes the note row, which is harmless. The table doctrine and
  IsSupportSheet only use the sheet name. Nothing breaks.
- **Docs:** STATUS_LATEST.md and HANDOFF describe "Normalized Source" as a loaded hidden table.
  They need a line saying it is connection-only. I did not edit the docs.
- **Route Reconciliation (if F3a is adopted):** same steps, plus the stale-prebake caveat. Also
  drop `('qry_RouteReconciliation', …)` from the gate `ORDER`.

## Patch

**tools/patches/a24_field_lookup_no_errors.py** (the main one; applied in my copy)
- Changes the three anchors above: 1 + 1 + 3 occurrences, each anchor count checked. A second run
  refuses with `anchor count 0 != 1`.
- Adds the integrity check `pq_field_lookups_raise_no_error`.
- Bumps VERSION, DISPLAY_VERSION and BUILD_NAME to A24.
- Adds the test tests/test_a24_field_lookup.py.
- Python lane unchanged.
- Diff of the dumped M, a23 → a24: only fxFirstField, fxRecordFieldOrDefault, fxInferRemediation
  (3 lines), and the version string in qry_Parameters.

**tools/patches/a25_normalized_connection_only.py** (optional, a product decision; applied on top
of a24 in my copy)
- Usage: `python3 a25… src/forge_lite.py tools/dev_workflow_gate.py`.
- Requires A24 (it checks the version anchor).
- Removes the load, rewrites the static note and tracker row 47, adds the integrity check
  `normalized_source_connection_only`, and removes Normalized from the gate ORDER and EXPECTED.

Verification. Each command's exit code was captured on its own; nothing was piped to tail before
the code was read.

| Step | a24 alone | a24 + a25 |
|---|---|---|
| `pytest -q tests/` | exit 0, 45 passed (44 old + 1 new) | exit 0, 45 passed |
| static build (`--static-only`, R01, TEST, mirror Run01_PROD_MIRROR) | exit 0 | exit 0 |
| GATE_RESULT: source_rows / vulnerability_poam / compliance_poam / compliance_baseline | 10923 / 560 / 123 / 97 | 10923 / 560 / 123 / 97 |
| `_m_balance_errors` (all 47 queries) | none | none |
| `_clean_build_integrity_gate()` False values | none | none (`normalized_source_connection_only` True) |

`release_status` is NOT_RELEASABLE in both cases. That comes from the known release blockers
that existed before (Executive Summary not live, and others), not from these patches.

Static a25 workbook, checked:
- Executive Summary row 47 = `qry_NormalizedSource | Connection only (not loaded) | CONNECTION ONLY | … | CONNECTION ONLY`
- The Normalized Source note says connection-only.

Not verified, because it needs the dev box:
- the actual refresh seconds;
- that Excel's `Record.FieldOrDefault` behaves as documented under privacy levels. It is a core M
  library function, not a connector, so I expect no firewall effect.

Suggested dev-box run tonight:
1. Build a24 and run the gate. Read NeedsClassification's time: it equals the new T_norm.
2. Then build a24 + a25.
Measuring each patch alone shows what each one saves.

## Open questions
1. What is the real 389 s in the Normalized load? Normalized-only M plus a 7.6 s Raw load cannot
   account for it. Is it a schema pass followed by a data pass with the terminal Table.Buffer, or
   something on the Excel side? A Dev-only probe query loaded through the gate,
   `= Table.RowCount(qry_NormalizedSource)`, would measure T_norm without any sheet write. After
   a25 it may no longer matter.
2. Which privacy levels do the dev box and prod give to File (C:\ACAS) and Current Workbook? If
   they differ (Private vs Organizational), the firewall buffers or splits more. That would
   explain Vuln ≈ 4× (F4).
3. Product owner: is it acceptable that Route Reconciliation is not loaded in prod (F3a), with
   the Dev gate parity check as its replacement? Is the loss of browsable Normalized rows
   acceptable (a25)?
4. Should the gate's per-table budget (180 s) also have a whole-refresh target? After a24 + a25,
   T3 Refresh All is the number the operator actually waits for.
5. Real ACAS exports have long Plugin Output (KB to tens of KB). Then the F6 text passes and
   `fxValidControlReference`, which tokenizes the whole output on vulnerability rows with no
   control, cost more than the mirror shows. Should a long-output corpus go into testdata?
