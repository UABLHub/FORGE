"""a27b: the Power Query side of every a27b rule, ported to Python from the generated M text, equals the Python lane.

EMUL = a Python port of the generated M. Each port asserts that the M text it copies is still in build_pq_queries(),
so an M change fails loudly instead of comparing stale logic. M text is emulated in UTF-16 code units. Native-only
assumptions are named where they are made (the Dev box confirms them):
  * TextEncoding.Unicode encodes a lone surrogate as U+FFFD (or errors, which the guard turns into false);
  * Text.FromBinary(..., 65001) replaces each invalid UTF-8 sequence with at least one U+FFFD.
Adopted reviewer tests: R2 review_r2_surrogates_test (cut guards), review_r2_fuzz_test (split join order, Baseline
marker, dates); ChatGPT B05 (reversed duplicate headers), M07, M08, M09.
"""
import datetime as dt
import random
import re
from collections import defaultdict
from pathlib import Path

import pytest

from test_rules import _load_generator
from test_a26a_emulated_m import m_decode, u, py
from test_a26b_routing_parity import m_canonical_table, m_safe_text

G = _load_generator()
Q = G.build_pq_queries("inputs", None)
FIXTURE = Path(__file__).resolve().parents[1] / "testdata" / "FORGE_A27B_PARITY_EDGE" / "inputs"
EMOJI = "\U0001F600"


def anchor(name, *snips):
    for s in snips:
        assert s in Q[name], f"M anchor moved in {name}: {s!r} (re-check the emulation)"


# --------------------------------------------------------------------------- cut guards (R2 B1)
GUARD = "(try (let b = Binary.ToList(Text.ToBinary(Text.Range({v}, {at}, 2), TextEncoding.Unicode, false)) in b{{1}} >= 216 and b{{1}} <= 219) otherwise false)"


def m_pair_at(t, i):
    """EMUL of the guard on M text t (one char per unit): UTF-16LE bytes of units i, i+1; b{1} is the high byte of unit i
    when it is a valid pair, else U+FFFD (FF) for a lone half. Native assumption stated in the module docstring."""
    a, b = ord(t[i]), ord(t[i + 1])
    first = a if (0xD800 <= a <= 0xDBFF and 0xDC00 <= b <= 0xDFFF) or not (0xD800 <= a <= 0xDFFF) else 0xFFFD
    return 216 <= (first >> 8) <= 219


def m_norm_output(s):
    anchor("fxNormOutput", GUARD.format(v="collapsed", at="499") + " then 499 else 500", "fxAsciiUpper(cut)")
    assert "Character.ToNumber" not in Q["fxNormOutput"]
    t = u(m_safe_text(s))
    collapsed = " ".join(p for p in re.split("[" + re.escape(G._A26B_WS) + "]", t) if p)
    if len(collapsed) > 500:
        collapsed = collapsed[:499] if m_pair_at(collapsed, 499) else collapsed[:500]
    return py("".join(chr(ord(c) - 32) if "a" <= c <= "z" else c for c in collapsed))


def m_title_cut(title):
    anchor("fxMakeFindingKey", GUARD.format(v="t", at="179") + " then 179 else 180")
    assert "Character.ToNumber" not in Q["fxMakeFindingKey"]
    t = u(m_safe_text(title))
    return py(t if len(t) <= 180 else (t[:179] if m_pair_at(t, 179) else t[:180]))


def m_cap_text(text):
    anchor("fxCapText", "k0 = 32767 - (24 + Text.Length(Text.From(n)))", GUARD.format(v="t", at="k0 - 1") + " then k0 - 1 else k0")
    assert "Character.ToNumber" not in Q["fxCapText"]
    t = u(text)
    n = len(t)
    if n <= 32767:
        return text
    k0 = 32767 - (24 + len(str(n)))
    k = k0 - 1 if m_pair_at(t, k0 - 1) else k0
    return py(t[:k]) + " ... (+" + str(n - k) + " more characters)"


@pytest.mark.parametrize("pos", [496, 497, 498, 499, 500, 501])
def test_norm_output_cut_guard_matches_python_around_unit_500(pos):
    s = "a" * pos + EMOJI + "b" * 20
    assert m_norm_output(s) == G.norm_output(s)


@pytest.mark.parametrize("output", ["Installed extension: Smile " + EMOJI, "User: \U00020BB7 (CJK Ext-B name)",
                                    "path C:\\Users\\a\\\U0001F4C1 Docs", EMOJI * 300, "x" + EMOJI * 300])
def test_norm_output_non_bmp_same_in_both_lanes(output):
    assert m_norm_output(output) == G.norm_output(output)


@pytest.mark.parametrize("pos", [177, 178, 179, 180])
def test_finding_key_title_cut_matches_python(pos):
    title = "T" * pos + EMOJI + "tail"
    assert m_title_cut(title) == G._a26b_cut_units(title, 180)


@pytest.mark.parametrize("delta", [-2, -1, 0, 1])
def test_cap_text_cut_guard_matches_python(delta):
    n = 40000
    k0 = 32767 - (24 + len(str(n)))
    t = "x" * (k0 - 1 + delta) + EMOJI
    t += "y" * (n - len(u(t)))
    assert len(u(t)) == n
    assert m_cap_text(t) == G.cap_text(t)


def test_guard_semantics_lone_halves_never_split():
    # A lone low half at the cut is not a pair: cut after it, as Python (only a high unit steps back).
    t = u("a" * 10) + "\udc00" + "b"
    assert not m_pair_at(t, 10) and not m_pair_at(t, 9)
    assert m_pair_at(u("a" + EMOJI), 1)


# --------------------------------------------------------------------------- decode (M08, R3) on every fixture file
@pytest.mark.parametrize("name", sorted(p.name for p in FIXTURE.glob("*.csv")))
def test_emulated_decode_matches_python_on_the_a27b_fixture(name):
    data = (FIXTURE / name).read_bytes()
    text, status = m_decode(Q["qry_RawSource"], data)
    d = G.decode_source_bytes(data)
    assert py(text) == d["text"]
    assert status == d["RowImportStatus"]


ENC_CASES = {
    "literal_fffd": ("Plugin ID,Severity\r\n1,caf\u00e9 \ufffd\r\n").encode(),
    "literal_fffd_and_invalid": ("Plugin ID,Severity\r\n1,\ufffd ").encode() + b"\xe9\r\n",
    "invalid_before_literal": ("Plugin ID,Severity\r\n1,").encode() + b"\xe2\xef\xbf\xbd\r\n",
    "stray_nul_byte1": b"P\x00lugin ID,Severity\r\n1,High\r\n",
    "stray_nul_late": b"Plugin ID,Severity\r\n1,Hi\x00gh\r\n",
    "utf16le_nobom": "Plugin ID,Severity\r\n1,High\r\n".encode("utf-16-le"),
    "utf16be_nobom": "Plugin ID,Severity\r\n1,High\r\n".encode("utf-16-be"),
    "utf16le_nobom_cjk_header": "\u4e2d\u6587,Plugin ID,Severity\r\n1,2,High\r\n".encode("utf-16-le"),
    "two_bytes": b"A\x00",
    "three_bytes": b"A\x00B",
}


@pytest.mark.parametrize("name", sorted(ENC_CASES))
def test_emulated_decode_matches_python_on_encoding_cases(name):
    data = ENC_CASES[name]
    text, status = m_decode(Q["qry_RawSource"], data)
    d = G.decode_source_bytes(data)
    assert py(text) == d["text"] and status == d["RowImportStatus"]


def test_encoding_rule_business_cases():
    # Valid UTF-8 with a literal U+FFFD stays UTF-8 (accents intact); one invalid byte means Windows-1252.
    assert G.decode_source_bytes(ENC_CASES["literal_fffd"])["Encoding"] == "UTF-8"
    assert G.decode_source_bytes(ENC_CASES["literal_fffd_and_invalid"])["Encoding"] == "WINDOWS-1252"
    assert G.decode_source_bytes(ENC_CASES["invalid_before_literal"])["Encoding"] == "WINDOWS-1252"
    # A stray NUL is a control character in a UTF-8 file, not UTF-16; real BOM-less UTF-16 is still found.
    assert G.decode_source_bytes(ENC_CASES["stray_nul_byte1"])["Encoding"] == "UTF-8"
    assert G.decode_source_bytes(ENC_CASES["utf16le_nobom"])["Encoding"] == "UTF-16LE"
    assert G.decode_source_bytes(ENC_CASES["utf16be_nobom"])["Encoding"] == "UTF-16BE"


# --------------------------------------------------------------------------- ParseOne: reserved headers, NOROWS (M07)
def m_export_names(names):
    anchor("qry_RawSource", "exportNames = A27eExportNames(Table.ColumnNames(t0)),",
           "renames = List.Select(List.Zip({Table.ColumnNames(t0), exportNames}), each _{0} <> _{1}),")
    reserved = re.findall(r'"([^"]*)"', re.search(r"A27bReserved = \{([^}]*)\}", Q["qry_RawSource"]).group(1))
    def reserved_name(c):
        k = " ".join(p for p in re.split("[" + re.escape(G._A26B_WS) + "]", c) if p)
        k = "".join(chr(ord(ch) + 32) if "A" <= ch <= "Z" else ch for ch in k)
        return k in reserved or k.startswith("__")
    used = set(names)
    out = []
    for c in names:
        if reserved_name(c):
            base = c + " (export)"
            dest, i = base, 0
            while dest in used:
                i += 1
                dest = f"{base}_{i}"
            used.add(dest)
            out.append(dest)
        else:
            out.append(c)
    return out


def m_export_name(c):
    return m_export_names([c])[0]


@pytest.mark.parametrize("name", ["SourceFile", "sourcefile", " Source\u00a0File ", "SOURCEPATH", "SourceRow", "ImportStatus",
                                  "importerror", "__a26b_merge_Plugin Output", "__x", "_x", "SourceFile_1", "Source File",
                                  "Plugin Output", "SourceFiles"])
def test_reserved_header_rename_same_in_both_lanes(name):
    assert m_export_name(name) == G.a27b_export_name(name)


def m_norows_status(status):
    anchor("qry_RawSource", 'importStatusOut = if not noRows then importStatus else if importStatus = "Imported" then "Imported_NOROWS" else importStatus & "_NOROWS",',
           'placeholder = #table({"SourceFile","SourcePath","ImportStatus","ImportError","SourceRow"}, {{name, PathWithoutTrailingSeparator(folderPath), importStatusOut, "No data rows", 1}})')
    return "Imported_NOROWS" if status == "Imported" else status + "_NOROWS"


@pytest.mark.parametrize("status", ["Imported", "Imported_NOHEADER", "Imported_CP1252_HEADERLINE3", "Imported_NOIDCOLUMN"])
def test_norows_status_same_in_both_lanes(status):
    assert m_norows_status(status) == G.a27b_with_token(status, "NOROWS")


def test_parse_one_reads_clean_files_from_the_binary():
    raw = Q["qry_RawSource"]
    assert ('if decoded[Value][Direct] and not prepared[Value][Removed] then Csv.Document(decoded[Value][Body], [Delimiter=",", Encoding=decoded[Value][Encoding], QuoteStyle=QuoteStyle.Csv, CsvStyle=CsvStyle.QuoteAfterDelimiter])'
            ' else Csv.Document(prepared[Value][Text], [Delimiter=",", QuoteStyle=QuoteStyle.Csv, CsvStyle=CsvStyle.QuoteAfterDelimiter])') in raw
    assert "Direct = idx = 0 and not hasCtrl" in raw and "Encoding = if bad then 1252 else enc" in raw
    # The binary path is taken exactly when the text path would parse the decoded text unchanged.
    assert "clean = if hasCtrl then Text.Combine(Text.SplitAny(t, A26aCtrl), \" \") else t" in raw


# --------------------------------------------------------------------------- header precedence across files (B05)
POOL = ["Plugin Output", "PLUGIN OUTPUT", "plugin  output", "Plugin Output_1", "Plugin Output.2", "PLUGIN OUTPUT_12", "Plugin ID"]


def m_combined(files):
    """Table.Combine: union of columns in first-appearance order; a file's missing columns are null."""
    cols = []
    for header, _ in files:
        for c in header:
            if c not in cols:
                cols.append(c)
    rows = [{c: (r.get(c) if c in header else None) for c in cols} for header, rs in files for r in rs]
    return cols, rows


def test_reversed_duplicate_headers_across_two_files_same_in_both_lanes():
    a = (["Plugin ID", "Plugin Output", "PLUGIN OUTPUT"], [{"Plugin ID": "1", "Plugin Output": "A canonical", "PLUGIN OUTPUT": "A upper"}])
    b = (["Plugin ID", "PLUGIN OUTPUT", "Plugin Output"], [{"Plugin ID": "2", "PLUGIN OUTPUT": "B upper", "Plugin Output": "B canonical"}])
    cols, rows = m_combined([a, b])
    m = m_canonical_table(cols, rows)
    p = [G._a26b_canonical_row(dict(r)) for _, rs in (a, b) for r in rs]
    assert [x["Plugin Output"] for x in m] == [x["Plugin Output"] for x in p] == ["A canonical", "B canonical"]


def test_header_precedence_fuzz_per_file_equals_combined():
    rnd = random.Random(27)
    for _ in range(400):
        files = []
        for f in range(rnd.randint(1, 3)):
            header = rnd.sample(POOL, rnd.randint(1, len(POOL)))
            rs = [{c: rnd.choice(["", " ", f"v{f}{i}{j}"]) for j, c in enumerate(header)} for i in range(2)]
            files.append((header, rs))
        cols, rows = m_combined(files)
        m = m_canonical_table(cols, rows)
        p = [G._a26b_canonical_row(dict(r)) for _, rs in files for r in rs]
        for mm, pp in zip(m, p):
            for k in ("Plugin Output", "Plugin ID"):
                assert m_safe_text(mm.get(k)) == m_safe_text(pp.get(k)), (files, k)


# --------------------------------------------------------------------------- D3 decision table (B06 / D3)
def m_d3(row_canon, family0, plugin0, cve, sev):
    anchor("qry_NormalizedSource",
           'metaCount = List.Count(List.Select(List.Transform({"SourceFile","SourcePath","SourceRow","ImportStatus","ImportError"}, (nm) => fxSafeText(Record.FieldOrDefault(r, nm, null))), each _ <> "")),',
           "blank = List.Count(allTextValues) <= 5 and List.Count(allTextValues) <= metaCount,",
           'noId = not inspector and plugin0 = "" and cve = "" and List.Contains({"Vulnerability","Unknown","Informational"}, family0),',
           'unclassified = List.Contains({"Critical","High"}, sev) and noId and not blank,',
           'needsClass = noId and not blank and not unclassified and family0 <> "Unknown",',
           'family = if blank then "Informational" else if unclassified then "Vulnerability" else if needsClass then "Unknown" else family0,',
           'infoVuln = family="Vulnerability" and sev="Info" and inspectorScanStatus<>"SUPPRESSED"',
           'routeStatus = if inspectorScanStatus="CLOSED" then "Closed by scan" else if infoVuln then "Informational Only"',
           'expected0 = if inspectorScanStatus="CLOSED" then "Source Pivot Only" else if infoVuln then "Source Pivot Only"',
           'confidence = if unclassified or needsClass or blank or (inspector and family = "Unknown") then "Low"',
           f'else if infoVuln then "{G.A27J_INFO_VULN_REASON}"', f'else if blank then "{G.A27B_REASON_BLANK}"', f'else if needsClass then "{G.A27B_REASON_NEEDS_CLASS}"',
           'allTextValues = List.Select(List.Transform(Record.FieldValues(r), each fxSafeText(_)), each _ <> ""),')
    all_text = sum(1 for v in row_canon.values() if m_safe_text(v))
    meta = sum(1 for k in G.A27B_METADATA_COLUMNS if m_safe_text(row_canon.get(k)))
    blank = all_text <= 5 and all_text <= meta
    no_id = plugin0 == "" and cve == "" and family0 in ("Vulnerability", "Unknown", "Informational")
    unclassified = sev in ("Critical", "High") and no_id and not blank
    needs = no_id and not blank and not unclassified and family0 != "Unknown"
    family = "Informational" if blank else "Vulnerability" if unclassified else "Unknown" if needs else family0
    ftype = "Unclassified" if unclassified else family
    info_vuln = family == "Vulnerability" and sev == "Info"
    status = "Needs Classification" if family == "Unknown" else "Informational Only" if info_vuln or family == "Informational" else "Routed"
    expected0 = "Source Pivot Only" if info_vuln else {"Vulnerability": "Vulnerability POAM", "Application": "Application POAM", "Compliance": "Compliance",
                 "Unknown": "Needs Classification"}.get(family, "Source Pivot Only")
    reason = (G.A27J_INFO_VULN_REASON if info_vuln else G.A27B_REASON_BLANK if blank else "Critical/High finding with no Plugin ID or CVE: Vulnerability POAM, unclassified (D3)"
              if unclassified else G.A27B_REASON_NEEDS_CLASS if needs else None)
    return family, ftype, status, expected0, reason


def _d3_rows():
    meta = {"SourceFile": "matrix.csv", "SourcePath": r"C:\x", "SourceRow": 2, "ImportStatus": "Imported"}
    rows = []
    for sev in ("Critical", "High", "Medium", "Low", "Info", "", "4", "None"):
        rows.append(dict(meta, Severity=sev, Name="no id finding", Host="h", **{"IP Address": "192.0.2.1"}))
        rows.append(dict(meta, Severity=sev, Name="vuln provenance no id", Scanner="Tenable.sc", **{"Scan Type": "Vulnerability Scan"}))
        rows.append(dict(meta, Severity=sev, **{"Plugin ID": "1234", "Plugin Name": "with plugin"}))
        rows.append(dict(meta, Severity=sev, CVE="CVE-2026-0001", Name="with cve"))
        rows.append(dict(meta, Severity=sev, **{"Rule ID": "SV-1234r1_rule", "CCI": "CCI-000366", "Compliance Result": "FAILED"}, Name="comp"))
        rows.append(dict(meta, Severity=sev, Project="p", Repository="r", CWE="CWE-79", Name="app"))
        rows.append(dict(meta, Severity=sev, Host="only a host"))
    rows.append(dict(meta))                                     # blank data row
    rows.append({"SourceFile": "x.csv", "SourcePath": "p", "ImportStatus": "Imported_NOROWS", "ImportError": "No data rows", "SourceRow": 1})
    rows.append({"SourceFile": "STIG_x.csv", "SourcePath": "p", "ImportStatus": "ERROR", "ImportError": "Csv.Document failed", "SourceRow": 1})
    return rows


def test_d3_decision_table_same_in_both_lanes():
    raws = _d3_rows()
    norm = G.normalize_rows([dict(r) for r in raws], {}, {})
    for raw, n in zip(raws, norm):
        canon = G._a26b_canonical_row(dict(raw))
        sev = G.normalize_severity(G.get_first(canon, "Severity", "Risk", "Risk Factor"))
        plugin0 = G.normalize_plugin_id(G.get_first(canon, "Plugin ID", "Plugin", "Plugin_ID", "PluginID", "ACAS Plugin ID",
                                                     "Nessus Plugin ID", "Tenable Plugin ID", "QID", "Scanner Finding ID"))
        cve = G._a26b_cve_from_row(canon)
        control = G._v25_extract_control(G.get_first(canon, "Control Reference", "Rule ID", "STIG ID", "CCI", "CCI ID", "Control ID",
                                                     "Control Number", "Vuln ID", "Requirement ID", "Check ID", "Rule_ID", "Stigid", "Vuln_ID"),
                                         G.get_first(canon, "Cross References", "CrossReferences", "CCI Reference", "References", "Ref", "Security Control"),
                                         G.get_first(canon, "Plugin Output", "Plugin Text", "Evidence", "Output", "Finding Details", "Actual Value"),
                                         G.get_first(canon, "Synopsis", "Plugin Name", "Name", "Description", "Check Text"))
        family0 = G._v25_classify_raw(canon, sev, cve, control, plugin0, "")["SourceFamily"]   # a26b-proven equal to M family0
        family, ftype, status, expected0, reason = m_d3(canon, family0, plugin0, cve, sev)
        assert (n["SourceFamily"], n["FindingType"], n["RouteStatus"]) == (family, ftype, status), raw
        if family != "Compliance":
            assert n["ExpectedRoute"] == expected0, raw
        if reason:
            assert n["RouteReason"] == reason, raw
            if reason != G.A27J_INFO_VULN_REASON:
                assert n["RouteConfidence"] == "Low", raw


# --------------------------------------------------------------------------- split join / Baseline caps (R2 M2, M06, m2)
def m_join_capped_plus(values, extra):
    anchor("fxJoinCappedPlus", 'Marker = (k as number) as text => "... (+" & Text.From(n - k + extra) & " more)",',
           "out = if extra <= 0 then fxJoinCapped(values) else", "fits = if n = 0 then {} else List.Generate(")
    if extra <= 0:
        full = "; ".join(values)
        if len(full) <= 32767:
            return full
        extra = 0
    n = len(values)
    lens = [len(v) for v in values]
    marker = lambda k: "... (+" + str(n - k + extra) + " more)"
    fits, k, L = [], 1, (lens[0] if n else 0)
    while n and k <= n and L + 2 + len(marker(k)) <= 32767:
        fits.append(k)
        L = L + 2 + (lens[k] if k < n else 0)
        k += 1
    shown = fits[-1] if fits else 0
    return marker(0) if shown == 0 else "; ".join(values[:shown] + [marker(shown)])


def m_split_join(values):
    anchor("fxSplitJoin", 'IsMarker = (p as text) as logical => Text.StartsWith(p, "... (+"),',
           'MarkerN = (p as text) as number => let mid = if Text.EndsWith(p, " more)") and Text.Length(p) > 12 then Text.Range(p, 6, Text.Length(p) - 12) else "" in if mid <> "" and Text.Select(mid, {"0".."9"}) = mid then Number.FromText(mid) else 0,',
           "entries = List.Sort(List.Distinct(List.Select(parts, each not IsMarker(_))), Comparer.Ordinal),",
           "extra = List.Sum({0} & List.Transform(List.Select(parts, IsMarker), MarkerN))", "fxJoinCappedPlus(entries, extra)")
    parts = [p.strip(" \t\n\v\f\r\x85\xa0\u3000") for v in values for p in u(m_safe_text(v)).split(";")]
    parts = [p for p in parts if p]
    marker = [p for p in parts if p.startswith("... (+")]
    entries = sorted(set(p for p in parts if not p.startswith("... (+")))      # Comparer.Ordinal on units
    extra = 0
    for p in marker:
        mid = p[6:len(p) - 6] if p.endswith(" more)") and len(p) > 12 else ""
        extra += int(mid) if mid and all("0" <= c <= "9" for c in mid) else 0
    return py(m_join_capped_plus(entries, extra))


def test_split_join_sorts_like_comparer_ordinal():
    """R2 m2: Python must order UTF-16 units, as M Comparer.Ordinal (U+FF21 sorts after a surrogate pair)."""
    vals = ["\uff21-host", EMOJI + "-host"]
    assert G._a26b_split_join(vals) == m_split_join(vals) == EMOJI + "-host; \uff21-host"


@pytest.mark.parametrize("values", [
    ["a; b", "b; c"],
    ["a; ... (+3 more)", "b"],
    ["a; ... (+3 more)", "b; ... (+3 more)"],
    ["... (+1 more)"],
    ["x; ... (+ more)", "y; ... (+12 more characters)"],
    [f"h{i:05d}.example.test (192.0.2.{i % 250})" for i in range(1500)],
    ["; ".join(f"h{i:05d}.example.test" for i in range(1400)) + "; ... (+600 more)", "; ".join(f"g{i:05d}" for i in range(900))],
    [EMOJI * 20000, "short"],
    ["z" * 40000],
])
def test_split_join_same_in_both_lanes(values):
    out = G._a26b_split_join(values)
    assert out == m_split_join(values)
    assert G._a26a_u16len(out) <= 32767


def test_split_join_fuzz():
    rnd = random.Random(9)
    for _ in range(300):
        vals = []
        for _ in range(rnd.randint(0, 4)):
            parts = [rnd.choice(["a", "b", "\u00e9", EMOJI, "\uff21", "x" * rnd.choice([1, 9000, 17000])]) + str(rnd.randint(0, 50))
                     for _ in range(rnd.randint(0, 5))]
            if rnd.random() < 0.4:
                parts.append(f"... (+{rnd.randint(0, 900)} more)")
            vals.append("; ".join(parts))
        assert G._a26b_split_join(vals) == m_split_join(vals), vals


def test_baseline_host_list_keeps_the_cap_marker():
    """R2 M2 (adopted): one check passing on 1500 hosts keeps a '... (+N more)' marker on the Baseline (both lanes)."""
    rows = [{"Plugin ID": "1000001", "Plugin Name": "Check", "Family": "Policy Compliance", "Severity": "Info",
             "IP Address": f"10.1.{i // 250}.{i % 250}", "DNS Name": f"host-{i:05d}.example.test", "Plugin Text": "PASSED",
             "Control Reference": "V-220706", "Compliance Result": "PASSED", "SourceFile": "c.csv", "SourcePath": "x", "SourceRow": i + 2}
            for i in range(1500)]
    data, _ = G.build_lifecycle_tables(G.normalize_rows(rows, {}, {}), [], [])
    hosts = data["Compliance Baseline"][0]["Host (IP)"]
    m = re.search(r"\.\.\. \(\+(\d+) more\)$", hosts)
    assert m and G._a26a_u16len(hosts) <= 32767
    assert len(hosts.split("; ")) - 1 + int(m.group(1)) == 1500        # every host shown or counted


def test_long_evidence_key_never_empties_the_baseline_evidence_list():
    """ChatGPT M06: an EvidenceVariantKey longer than the cell limit leaves a marker, not an empty list."""
    rows = [{"Plugin ID": "1000002", "Plugin Name": "Check", "Family": "Policy Compliance", "Severity": "Info", "IP Address": "10.2.0.1",
             "Plugin Text": "PASSED " + "z" * 30000, "Control Reference": "V-220707", "Compliance Result": "PASSED",
             "SourceFile": "c.csv", "SourcePath": "x", "SourceRow": 2}]
    data, _ = G.build_lifecycle_tables(G.normalize_rows(rows, {}, {}), [], [])
    assert data["Compliance Baseline"][0]["EvidenceVariantKeyList"] == "... (+1 more)"


# --------------------------------------------------------------------------- dates (R2 m1), NewWindowDays (R2 m4), CVE (R4 F6)
def m_parse_date(v):
    anchor("fxParseDate", 'num = (x as text) as nullable number => if x <> "" and Text.Select(x, {"0".."9"}) = x then Number.FromText(x, "en-US") else null,')
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    t0 = m_safe_text(v)
    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    tok = [x for x in re.split("[ \t]", t0.replace(",", " ")) if x]
    first = tok[0] if tok else ""
    num = lambda x: int(x) if x and all("0" <= c <= "9" for c in x) else None

    def mk(y, m, d):
        try:
            return dt.date(y, m, d) if None not in (y, m, d) else None
        except Exception:
            return None
    iso = mk(num(first[:4]), num(first[5:7]), num(first[8:10])) if len(first) >= 10 and first[4] in "-/" else None
    sp = first.split("/")
    sy = num(sp[2]) if len(sp) == 3 and len(sp[2]) >= 2 else None
    slash = None if sy is None else mk(2000 + sy if sy < 100 else sy, num(sp[0]), num(sp[1]))
    mi = months.index(first[:3].upper()) if len(first) >= 3 and first[:3].upper() in months else -1
    named = mk(num(tok[2]), mi + 1, num(tok[1])) if mi >= 0 and len(tok) >= 3 else None
    dp = first.split("-")
    dmi = months.index(dp[1][:3].upper()) if len(dp) == 3 and len(dp[1]) >= 3 and dp[1][:3].upper() in months else -1
    dmy = mk(num(dp[2]), dmi + 1, num(dp[0])) if dmi >= 0 else None
    return iso or slash or named or dmy


DATE_CASES = ["2026-12-28", "2026/12/28", "2026-12-28T10:00:00Z", "12/28/2026", "12/28/26", "1/2/2026", "Dec 28, 2026",
              "Jul 5, 2026 12:00:00 EDT", "28-Dec-2026", "28-December-2026", "2026-7-5", "", "n/a", "13/28/2026",
              "12/28/2026.", "2026-12-2.", "Dec 28 2026", "+12/28/2026", "12/ 28/2026", "1e1/2/2026", "2026-02-30",
              "\u0661\u0662/28/2026", "1_2/28/2026", "Jan 1, 2026 08:00:00 EST"]


@pytest.mark.parametrize("v", DATE_CASES)
def test_parse_date_same_in_both_lanes(v):
    assert G.parse_date(v) == m_parse_date(v)


def test_parse_date_rejects_typed_trailing_period():
    assert G.parse_date("12/28/2026.") is None and G.parse_date("2026-12-2.") is None and G.parse_date("1e1/2/2026") is None
    assert G.parse_date("12/28/2026") == dt.date(2026, 12, 28)


def m_new_window_days(v):
    anchor("fxNewWindowDays", 'params{[Parameter = "NewWindowDays"]}[Value]',
           'ok = List.Count(parts) <= 2 and whole <> "" and Text.Select(whole, {"0".."9"}) = whole and Text.Select(frac, {"0".."9"}) = frac,',
           'n = if not ok then null else if Text.Remove(frac, {"0"}) <> "" then -1 else Number.FromText(whole, "en-US")',
           "if n = null or n < 0 or n > 3650 or n <> Number.RoundDown(n) then 35 else n")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        t = str(int(v)) if float(v).is_integer() else repr(float(v))      # Text.From(number)
    else:
        t = m_safe_text(v)
    parts = t.split(".")
    whole = parts[0]
    frac = parts[1] if len(parts) == 2 else ""
    ok = len(parts) <= 2 and whole != "" and all("0" <= c <= "9" for c in whole) and all("0" <= c <= "9" for c in frac)
    n = None if not ok else -1 if frac.replace("0", "") else int(whole)
    return 35 if n is None or n < 0 or n > 3650 else n


@pytest.mark.parametrize("value,expected", [(35, 35), (14.0, 14), ("7", 7), ("0", 0), (" 10 ", 10), ("", 35), (None, 35),
                                            ("-1", 35), ("2.5", 35), ("abc", 35), ("inf", 35), ("99999", 35), ("30.0", 30),
                                            ("30.", 30), ("1,4", 35), ("1e1", 35), ("+7", 35), ("3650", 3650), ("3651", 35)])
def test_new_window_days_same_in_both_lanes(value, expected):
    assert G.a26c_new_window_days(value) == m_new_window_days(value) == expected


@pytest.mark.parametrize("text", ["no identifiers here", "CVE-2026-1234", "cve-2026-12345, (CvE-2026-0001).", "xcve-2026-1234",
                                  "\uff43ve-2026-1234", "Description without the head 2026-1234", "", "CVE-2026-1234" + EMOJI])
def test_cve_prefilter_never_changes_the_list(text):
    """R4 F6: the prefilter is exact. A token survives Norm only with a [cC][vV][eE]- head, which contains "cve-" in any
    ASCII case; OrdinalIgnoreCase folds no other character to c, v or e. a26b's full tokenizing port is the reference."""
    from test_a26b_routing_parity import m_cve_list
    anchor("fxCVEList", 'toks = if not Text.Contains(fxSafeText(value), "cve-", Comparer.OrdinalIgnoreCase) then {} else List.Select(')
    prefiltered = "" if "cve-" not in m_safe_text(text).lower() else m_cve_list(text)
    assert G._a26b_cve_list(text) == prefiltered == m_cve_list(text)


# --------------------------------------------------------------------------- Route Reconciliation (R3-4)
def m_route_reconciliation(norm, data):
    anchor("qry_RouteReconciliation", 'BaseFindings = Table.Buffer(Table.Distinct(Table.SelectColumns(Table.SelectRows(qry_ComplianceBaseline, each fxSafeText([FindingKey]) <> ""), {"FindingKey"}))),',
           'add = fxSafeText([ExpectedRoute]) = "Compliance Baseline" and not Table.IsEmpty([_Base]) and not List.Contains(a, "Compliance Baseline")',
           'Result = Table.AddColumn(Rebased,"RouteResult",each if fxSafeText([ActualRoute])="" then "ORPHAN"')
    actual = defaultdict(set)
    for sheet in ("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline"):
        for r in data[sheet]:
            actual[m_safe_text(r.get("POAMRowKey"))].add(sheet)
    base = {m_safe_text(r.get("FindingKey")) for r in data["Compliance Baseline"] if m_safe_text(r.get("FindingKey"))}
    out = []
    for r in norm:
        exp = m_safe_text(r.get("ExpectedRoute"))
        if exp not in ("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline"):
            continue
        a = sorted(actual.get(m_safe_text(r.get("POAMRowKey")), set()))
        if exp == "Compliance Baseline" and m_safe_text(r.get("FindingKey")) in base and "Compliance Baseline" not in a:
            a = sorted(a + ["Compliance Baseline"])
        act = "; ".join(a)
        out.append("ORPHAN" if not act else "MISROUTED" if exp not in a else "MULTI-ROUTE" if len(a) > 1 else "PASS")
    return out


def test_route_reconciliation_has_no_orphan_for_a_merged_baseline_row():
    """R3-4 (pending test adopted): one check passing with two outputs is one Baseline row; both source rows PASS."""
    rows = [{"Plugin ID": "1000003", "Plugin Name": "Check", "Family": "Policy Compliance", "Severity": "Info",
             "IP Address": f"10.3.0.{i}", "Plugin Text": f"PASSED output {i}", "Control Reference": "V-220708",
             "Compliance Result": "PASSED", "SourceFile": "c.csv", "SourcePath": "x", "SourceRow": i + 2} for i in range(2)]
    norm = G.normalize_rows(rows, {}, {})
    data, _ = G.build_lifecycle_tables(norm, [], [])
    assert len(data["Compliance Baseline"]) == 1
    py_results = [r["RouteResult"] for r in data["Route Reconciliation"]]
    assert py_results == m_route_reconciliation(norm, data) == ["PASS", "PASS"]


def test_route_reconciliation_same_in_both_lanes_on_the_fixture():
    raw, _ = G.load_source_rows(FIXTURE)
    norm = G.normalize_rows(raw, {}, {})
    data, _ = G.build_lifecycle_tables(norm, [], [])
    assert [r["RouteResult"] for r in data["Route Reconciliation"]] == m_route_reconciliation(norm, data)
    assert {r["RouteResult"] for r in data["Route Reconciliation"]} == {"PASS"}


# --------------------------------------------------------------------------- culture-free upper case (R2 m3)
def test_no_culture_dependent_text_upper_outside_f1_functions():
    for name, body in Q.items():
        if name in G.A27B_F1_OWNED_QUERIES:
            continue
        for m in re.finditer(r"Text\.Upper\(", body):
            # the call must carry a culture argument: find its top-level comma
            depth, i, comma, in_str = 1, m.end(), False, False
            while depth:
                ch = body[i]
                if in_str:
                    in_str = ch != '"'
                elif ch == '"':
                    in_str = True
                elif ch in "({[":
                    depth += 1
                elif ch in ")}]":
                    depth -= 1
                elif ch == "," and depth == 1:
                    comma = True
                i += 1
            assert comma, (name, body[m.start():i])


def test_culture_free_upper_rewrite():
    f = G.a27b_culture_free_upper
    assert f('Text.Upper(x)') == 'Text.Upper(x, "en-US")'
    assert f('Text.Upper(Text.Start(a, 3))') == 'Text.Upper(Text.Start(a, 3), "en-US")'
    assert f('Text.Upper(x, "en-US")') == 'Text.Upper(x, "en-US")'
    assert f('Text.Upper(Text.Combine({a, "(,)"}, ","))') == 'Text.Upper(Text.Combine({a, "(,)"}, ","), "en-US")'
    assert f('Text.Upper(Text.Upper(x))') == 'Text.Upper(Text.Upper(x, "en-US"), "en-US")'
    assert f('a & Text.Upper("say ""hi)""") & b') == 'a & Text.Upper("say ""hi)""", "en-US") & b'
