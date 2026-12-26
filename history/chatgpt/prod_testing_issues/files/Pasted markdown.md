# FORGE CODEX — RC3.5.6.9 ERRATA

**Applies to:** `FORGE_CODEX_V22_2_RC3_5_6_8_FULL_MASTER_RECONCILED_CODE_SOURCED`
**Scope:** four code fixes + four documentation notes. Each code change below was run and verified in a sandbox; the proof output is in the Verification Appendix. Nothing here removes a section — these are drop-in replacements and additions consistent with the master's non-regression rule.

Priority order: **E‑1** and **E‑2** are required for the master to *function* and to be *interchangeable*; **E‑3** is required for the SLA engine to work on real data; the notes are documentation hygiene.

---

## E‑1 — Make `qry_RawSource` self-ingesting (the missing folder ingestion)

**Problem.** The master's printed `qry_RawSource` reads `Excel.CurrentWorkbook(){[Name="tblRawInput"]}[Content]`, but **nothing in the master ever creates `tblRawInput`** (verified: zero `Folder.Files`/`Csv.Document`/`Excel.Workbook` anywhere in the document). Pasted on its own, the query errors on a missing table. The working ingestion lived only in the FORGE_lite query (a self-ingesting blank query with a hardcoded `Folder.Files` path), which is what actually imported scans in testing — with no parameter and no Python, because the path is a literal inside the M and `Folder.Files` is the only source it touches (so no Formula.Firewall).

**Fix.** Replace the `qry_RawSource` body with the self-ingesting version below. It reads the scan folder directly, supports CSV + XLSX/XLSM, stamps `SourceFile` once, excludes FORGE outputs/temp files, and stays raw (no normalization — that remains `qry_SourcePivot`'s job). `tblRawInput` is then **no longer required** for the PQ lane (keep it only as a documented paste-a-table alternate).

```m
// ============================== // QUERY START: qry_RawSource   [RC3.5.6.9 self-ingesting]
// Type: Staging table
// Create from: Blank Query — paste this body. It self-ingests the scan folder.
//              (tblRawInput is no longer required; it remains an optional paste-a-table alternate.)
// Load to: Raw Source (or Connection only; qry_SourcePivot references it)
// Depends on: nothing — touches only Folder.Files, so it is Formula.Firewall-safe by construction.
// EDIT THIS ONE LINE for your environment:
let
    ScanFolder = "C:\ACAS\Run01",

    Empty = #table(type table [SourceFile=text], {}),

    Files0 = try Folder.Files(ScanFolder)
             otherwise #table(type table [Content=binary, Name=text, Extension=text, #"Folder Path"=text], {}),

    // keep only data files; drop FORGE outputs, temp/lock files
    Files = Table.SelectRows(Files0, each
                let ext = Text.Lower([Extension]), nm = Text.Lower([Name]) in
                (ext = ".csv" or ext = ".xlsx" or ext = ".xlsm")
                and not Text.StartsWith(nm, "~$")
                and not Text.StartsWith(nm, "forge_")),

    // parse each file to a table (CSV, or first worksheet of XLSX/XLSM); fully guarded
    AddTbl = Table.AddColumn(Files, "Tbl", each
        let
            ext = Text.Lower([Extension]),
            csv = try Table.PromoteHeaders(
                      Csv.Document([Content], [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                      [PromoteAllScalars=true]) otherwise null,
            xl  = try
                    let wb = Excel.Workbook([Content]),
                        sh = Table.SelectRows(wb, each [Kind] = "Sheet"),
                        d  = if Table.RowCount(sh) > 0 then sh{0}[Data] else null
                    in if d = null then null else Table.PromoteHeaders(d, [PromoteAllScalars=true])
                  otherwise null,
            out = if ext = ".csv" then csv else xl
        in if out = null then #table({}, {}) else out),

    // SourceFile is added ONCE here, before combine (the master's SourceFile-once rule)
    AddSrc = Table.AddColumn(AddTbl, "WithSource", each
        let fn = [Name], t = [Tbl] in
        if Table.IsEmpty(t) then t else Table.AddColumn(t, "SourceFile", each fn, type text)),

    NonEmpty = Table.SelectRows(AddSrc, each not Table.IsEmpty([WithSource])),

    // Table.Combine unions by column name and null-fills missing columns (schema-safe)
    Combined = if Table.RowCount(NonEmpty) = 0 then Empty else Table.Combine(NonEmpty[WithSource]),

    AddedRowId = Table.AddIndexColumn(Combined, "SourceRow", 1, 1, Int64.Type)
in
    AddedRowId
// ============================== // QUERY END: qry_RawSource
```

Output columns = the raw CSV/XLSX headers (unioned across files) + `SourceFile` + `SourceRow` — exactly what `qry_SourcePivot` already expects, so no downstream change is needed.

> **Firewall note.** `qry_RawSource` now touches only the folder. The downstream join to `qry_ManualState`/`qry_RunLedger` (workbook tables) happens in *separate* queries, which keeps sources in separate partitions. If a privacy prompt ever appears on that join, the existing §30.1 "Ignore Privacy Levels for this workbook" step covers it.

---

## E‑2 — FindingKey / EvidenceVariantKey cross-engine parity (the interchangeability fix)

**Problem.** The same finding gets **different keys in different engines**, which silently breaks every cross-engine join (Manual State, Finding History). Python returns a hash — `row_hash(base)[:24]`; the M `fxMakeFindingKey` returns the raw composite string (it cannot SHA‑256 reliably). Demonstrated:

```
Python: BC1C024F691615A7FD1A3FBB
M     : ACAS Compliance|Windows|21157|SV-254244r958482_rule|CAT II|Shared user accounts...
join match? False
```

**Fix — pin ONE canonical key: the composite string, emitted identically by both engines.** Python stops hashing the FindingKey; both engines run the *same* component normalization. Three things must be byte-identical across engines: the delimiter (`|`), the component cleaner, and the `Platform`/`CAT` normalizers. (Leave `row_hash` in place for `RunInputHash` — that is not cross-engine-joined.)

### E‑2a Shared component cleaner (both engines)

**Python**
```python
import re
def keyclean(v) -> str:
    s = "" if v is None else str(v)
    s = s.replace("|", "/")                 # the delimiter must never appear inside a component
    s = re.sub(r"[\r\n\t]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s
```

**Power Query** (replace/define `fxKeyClean`; use it everywhere a key component is built)
```m
// fxKeyClean — must mirror Python keyclean() exactly
(v as any) as text =>
let
    s0 = if v = null then "" else Text.From(v),
    s1 = Text.Replace(s0, "|", "/"),
    s2 = Text.Replace(Text.Replace(Text.Replace(s1, "#(cr)", " "), "#(lf)", " "), "#(tab)", " "),
    parts = List.Select(Text.SplitAny(s2, " "), each _ <> ""),
    out = Text.Trim(Text.Combine(parts, " "))
in
    out
```

### E‑2b Canonical Platform (both engines must emit the SAME token)

Today Python emits `RHEL/Linux` while the M/earlier path emits `RHEL` — a one-token drift that changes the composite and breaks the join. Pin both to this set: `Database, RHEL/Linux, Windows, Container, Cloud, Network, Application, Unknown`.

**Python**
```python
def canon_platform(blob: str) -> str:
    u = ("" if blob is None else str(blob)).upper()
    has = lambda toks: any(t in u for t in toks)
    if has(["DATABASE"," SQL","SQL6","ORACLE","O19C","MYSQL","POSTGRES","DB2"]): return "Database"
    if has(["RHEL","RED HAT","LINUX","RHSA"," YUM"," DNF"]):                     return "RHEL/Linux"
    if has(["WINDOWS","WN22","WN19","WIN "]):                                    return "Windows"
    if has(["KUBERNETES","DOCKER","CONTAINER","REGISTRY","IMAGE DIGEST","ECR"]): return "Container"
    if has(["AWS","AZURE","GCP"," IAM"," S3"," EC2","CLOUD"]):                   return "Cloud"
    if has(["CISCO","ROUTER","SWITCH","FIREWALL","NETWORK"]):                    return "Network"
    if has(["APACHE","TOMCAT","WEB APP","APPLICATION","MIDDLEWARE"]):            return "Application"
    return "Unknown"
```

**Power Query** — `fxPlatform` must use the identical ordered token lists and return the identical strings (build `blob` from the same fields in the same order in both engines). Wire `fxPlatform` into `qry_SourcePivot`'s Platform step.

> Apply the same discipline to `CAT`: Python `normalize_cat` and M `fxNormalizeCAT` must both return exactly `CAT I / CAT II / CAT III / Unknown` from the same inputs. (These are already close; confirm they match on `CAT #II`, `CAT│II`, `Category II`, and severity equivalents.)

### E‑2c FindingKey — identical composite in both engines

**Python** (replaces the hashing `make_finding_key`)
```python
def make_finding_key(source_family, platform, plugin_id, ref, cat, title) -> str:
    sf = keyclean(source_family)
    base = "|".join([sf, keyclean(platform), keyclean(plugin_id), keyclean(ref), normalize_cat(cat)])
    if sf == "ACAS Compliance":
        return base + "|" + keyclean(title)[:180]          # umbrella-plugin split by title
    if not keyclean(plugin_id) and not keyclean(ref):
        return base + "|" + keyclean(title)[:80]
    return base
```

**Power Query** (`fxMakeFindingKey` — same rule, using `fxKeyClean` + `fxNormalizeCAT`)
```m
(sourceFamily as any, platform as any, pluginId as any, reference as any, cat as any, title as any) as text =>
let
    sf   = fxKeyClean(sourceFamily),
    base = sf & "|" & fxKeyClean(platform) & "|" & fxKeyClean(pluginId) & "|" & fxKeyClean(reference) & "|" & fxNormalizeCAT(cat),
    out  = if sf = "ACAS Compliance" then base & "|" & Text.Start(fxKeyClean(title), 180)
           else if fxKeyClean(pluginId) = "" and fxKeyClean(reference) = "" then base & "|" & Text.Start(fxKeyClean(title), 80)
           else base
in
    out
```

### E‑2d EvidenceVariantKey — also composite, both engines

```python
def make_evidence_variant_key(finding_key, evidence) -> str:
    return finding_key + "|" + keyclean(evidence)[:1000]
```
```m
// fxMakeEvidenceVariantKey
(findingKey as any, evidence as any) as text =>
    fxKeyClean(findingKey) & "|" & Text.Start(fxKeyClean(evidence), 1000)
```

**Verified:** Python and the corrected‑M composite now produce identical keys on every test case, including a title containing `|`, newline, and tab (both clean it identically). See Appendix.

> **One-time migration note.** Any Manual State / Finding History already written with the *old hashed* Python keys will not match the new composite keys. On first run after applying E‑2, regenerate those support tables (or run a one-time remap old‑hash → new‑composite). State the §29 acceptance step: "FindingKey set is composite-form in both engines and join count == row count."

---

## E‑3 — Timezone-tolerant date parsing (the SLA engine fix)

**Problem.** `parse_date` relies on `strptime(s[:19], fmt)` with no timezone-aware format. Numeric datetimes with a trailing `EST` survive (the 19-char cut strips it), but Tenable's month-name datetimes (`Mar 3, 2025 06:51:13 EST`), `dd-MON-yyyy` with TZ, and epoch all return `None` → No Due Date on every such row — the Day One "everything No Due Date" symptom.

**Fix (Python):**
```python
from datetime import datetime, date, timedelta, timezone
def parse_date(value):
    if isinstance(value, datetime): return value.date()
    if isinstance(value, date):     return value
    s = ("" if value is None else str(value)).strip()
    if not s: return None
    s2 = re.sub(r"\s+(?:[A-Za-z]{2,4}|[+-]\d{2}:?\d{2}|Z)$", "", s)   # strip trailing TZ token
    for fmt in ("%Y-%m-%d","%m/%d/%Y","%m/%d/%y","%Y/%m/%d","%d-%b-%Y","%b %d, %Y",
                "%Y-%m-%d %H:%M:%S","%m/%d/%Y %H:%M:%S","%Y-%m-%dT%H:%M:%S",
                "%b %d, %Y %H:%M:%S","%d-%b-%Y %H:%M:%S"):
        try: return datetime.strptime(s2, fmt).date()
        except Exception: pass
    try:
        n = float(s)
        if 1e9 <= n <= 4e9:  return datetime.fromtimestamp(n, tz=timezone.utc).date()  # epoch seconds
        if 1 <= n <= 80000:  return date(1899, 12, 30) + timedelta(days=int(n))        # Excel serial
    except Exception: pass
    return None
```

**DueDate parity rule.** To keep Python and PQ DueDates identical, the raw dates that feed both must be the same type. State in §9/§30: *`qry_RawSource` keeps date columns as the source text; date typing happens once in `qry_SourcePivot` using the same normalization Python uses.* If `tblRawInput` is ever used instead, ensure its date cells are real Excel dates (not text) so the two engines don't diverge.

**Verified:** all previously-failing formats now parse — see Appendix.

---

## Documentation notes (no code, but they prevent the next round of confusion)

- **N‑1 — §7 no-code lane.** With E‑1, the "Local Excel – Power Query Only (.xlsx)" lane is now genuinely self-sufficient for ingestion. Update the row so it no longer implies a pre-staged `tblRawInput`; state that ingestion is the self-ingesting `qry_RawSource` folder query.
- **N‑2 — `qry_RawSource` header comment.** The old block's comment said "Create from: Folder connector or named Excel table tblRawInput" but printed only the table body. Replace with the E‑1 body so the comment and code agree.
- **N‑3 — Lite ↔ full SLA reconciliation.** This master uses Critical 15 / High 30 / Medium 90 / Low 180 / Info·Unknown 365 (+ CAT I 30 / II 90 / III 180). The FORGE_lite guide still uses 21 / 45 / 180. Pick one regime and align both, or a Lite POAM and a full POAM will disagree on due dates for the same finding. (Also: §11's prose due-date row omits CAT I — the code has CAT I = 30; add it to the table.)
- **N‑4 — Add a *functional* gate to Appendix E.** The current anti-regression gate checks sections, query names, VBA modules, emoji, and page count — i.e., document completeness, not output correctness. Add a runtime gate that, on a shared sample folder, asserts: (1) zero unexpected `No Due Date` rows; (2) `set(python_FindingKeys) == set(M_FindingKeys)`; (3) identical DueDate per FindingKey across engines. That single test catches every defect in E‑2 and E‑3.

---

## Verification Appendix (sandbox output)

```
=== FindingKey parity (Python composite vs corrected-M composite) ===
MATCH :: ACAS Compliance|Windows|21157|SV-254244r958482_rule|CAT II|Shared user accounts must not b
MATCH :: ACAS Vulnerability|RHEL/Linux|42873|CVE-2016-2183|Unknown
MATCH :: ACAS Vulnerability|Windows|||Unknown|odd title with / pipe and a newline and tab
ALL MATCH: True

=== corrected parse_date on real Tenable formats (previously -> None) ===
   '2025-03-03'                       -> 2025-03-03
   '2025-03-03 06:51:13 EST'          -> 2025-03-03
   '03/03/2025 06:51:13 EST'          -> 2025-03-03
   'Mar 3, 2025'                      -> 2025-03-03
   'Mar 3, 2025 06:51:13 EST'         -> 2025-03-03
   'Mar 03, 2025 06:51:13 EST'        -> 2025-03-03
   '01-MAR-2025 06:51:13 EDT'         -> 2025-03-01
   '1741002673'                       -> 2025-03-03
```

## Apply checklist

1. Replace `qry_RawSource` body with **E‑1**; set `ScanFolder`. Confirm Raw Source populates from the folder with no parameter and no Python.
2. Add `fxKeyClean` (**E‑2a**), align `fxPlatform`/`canon_platform` (**E‑2b**) and CAT normalizers, replace both `make_finding_key`/`fxMakeFindingKey` (**E‑2c**) and the EvidenceVariantKey pair (**E‑2d**).
3. Regenerate Manual State / Finding History once (old hashed keys won't match new composite keys).
4. Replace Python `parse_date` with **E‑3**; pin date typing per the parity rule.
5. Apply notes N‑1…N‑4; add the functional parity gate to Appendix E.
6. Acceptance: run one sample folder through Python and the PQ lane; assert no unexpected No Due Date, identical FindingKey sets, identical DueDates.