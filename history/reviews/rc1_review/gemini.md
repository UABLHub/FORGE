# Gemini review of RC1 (2026-12-28, from its chat; Gemini can't read the repo)

Asked five Excel/Power Query questions; answers summarized with Gemini's own confidence marks.

1. **INDIRECT in the Executive Summary.** Survives table delete/re-create and the .xlsx save (sure).
   ~80 volatile COUNTIFS over ≤5,000 rows: tens to low hundreds of ms per edit (unsure on ms; sure it is
   not multi-second). Non-volatile alternative that also survives re-creation: whole-column refs to the
   fixed sheet/column, e.g. COUNTIFS('Vulnerability POAM'!$D:$D,"High"); safe because the build
   generates both layout and formulas (sure).
2. **Manual State MatchStatus, SUMPRODUCT(--EXACT(...)).** 1,000 × 5,000 × 3 = 15M comparisons per
   recalc; if volatile (INDIRECT) that runs on every edit → multi-second lag (sure it lags if volatile).
   Fixes: emit a short hash token and match on it with COUNTIF/XMATCH; or a LEFT(key,200) prefilter
   with EXACT on the few matches; at minimum point at direct ranges, not INDIRECT (sure).
3. **qry_RawSource decode.** HIGH RISK: Raw Source is evaluated once per loaded table (6x).
   Text.SplitAny + Text.Combine over the whole file text allocates many chunks and re-concatenates the
   file 6 times; on 10–50 MB CSVs that can spike RAM and add tens of seconds per evaluation (sure on the
   mechanism, unsure on seconds). Cheaper: Csv.Document(binary, [Encoding=<BOM-chosen code page>])
   streams without a full-text copy; strip control characters with chained Text.Replace, or only on the
   parsed free-text columns. Verify the cleaning never strips CR/LF (it would destroy row boundaries).
4. **Compliance POAM reading tblBaselineSeed/tblParameters plus qry_NormalizedSource in one query.**
   Firewall error if privacy levels differ; even when they match, partition buffering can slow it (sure).
   Safe pattern: read the operator tables in tiny connection-only helper queries that select the needed
   columns and buffer them, and reference those helpers.
5. **NestedJoin with a buffered Manual State.** Fast at 1,000 rows if both key columns are typed text
   (mixed or any types can fall back to slow comparisons or miss); SelectColumns before Table.Buffer;
   join after the route filter (sure).

Gemini's pre-run priorities: (a) replace INDIRECT/SUMPRODUCT-EXACT on Manual State with non-volatile
references and ideally a short hash key; (b) verify the qry_RawSource cleaning keeps CR/LF and benchmark
it against Csv.Document(binary, [Encoding]).
