"""a26b: routing correctness and Python/M parity on inputs the mirror corpus never exercises.

Adopted from history/reviews/swarm_2026-12-28/pending_tests/swarm_parity_cases.py (H1, H3, H4, H5, H6,
M1-M5, L1). Two kinds of evidence, as there:
  * PY   - the real Python lane.
  * EMUL - a Python port of the generated M (a26b text). Each port asserts that the M text it copies
           is still in build_pq_queries(), so an M change fails loudly instead of comparing stale logic.
           M text is emulated in UTF-16 code units (Text.Length / Text.Start / Text.At semantics).
EMUL results are reasoning, not native-Excel proof.
"""
import csv
import io
import pathlib
import sys
import zipfile
from collections import defaultdict

import pytest

from test_rules import _load_generator, comp, vuln

G = _load_generator()
_argv = sys.argv
sys.argv = ["x"]
try:
    Q = G.build_pq_queries(pathlib.PureWindowsPath(r"C:\ACAS\Run01"), None)
finally:
    sys.argv = _argv
ROOT = pathlib.Path(__file__).resolve().parents[1]


def anchor(query, *snippets):
    for s in snippets:
        assert s in Q[query], f"M anchor moved in {query}: {s!r} (re-check the emulation)"


# ---------------------------------------------------------------------------------------------
# EMUL primitives (M text = UTF-16 code units)
# ---------------------------------------------------------------------------------------------
def u16(s):
    b = s.encode("utf-16-le", "surrogatepass")
    return "".join(chr(int.from_bytes(b[i:i + 2], "little")) for i in range(0, len(b), 2))


def from_u16(s):
    return s.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "surrogatepass")


# .NET Char.IsWhiteSpace (Text.Trim)
_NET_WS = "\t\n\v\f\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"


def m_safe_text(v):
    return "" if v is None else str(v).strip(_NET_WS)


def m_first_field(r, names):
    for n in names:
        v = m_safe_text(r.get(n)) if n in r else ""
        if v:
            return v
    return ""


def m_split_any(s, delims):
    out, cur = [], ""
    for ch in s:
        if ch in delims:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


def m_ascii_upper(x):
    anchor("fxAsciiUpper", 'Binary.Length(Text.ToBinary(x, TextEncoding.Utf8, false)) = Text.Length(x) then Text.Upper(x, "en-US")',
           "Text.Replace(s, Character.FromNumber(97 + i), Character.FromNumber(65 + i))")
    return "".join(chr(ord(c) - 32) if "a" <= c <= "z" else c for c in x)


M_WS = G._A26B_WS


M_PAIR_GUARD = "TextEncoding.Unicode, false)) in b{1} >= 216 and b{1} <= 219) otherwise false)"  # a27b cut guard


def m_pair_at(t, i):
    """a27b EMUL of the cut guard: Text.ToBinary(Text.Range(t, i, 2), TextEncoding.Unicode) has high byte D8..DB at b{1}
    only for a valid surrogate pair (.NET encodes a lone half as U+FFFD, high byte FF)."""
    a, b = ord(t[i]), ord(t[i + 1])
    return 0xD800 <= a <= 0xDBFF and 0xDC00 <= b <= 0xDFFF


def m_norm_output(s):
    anchor("fxNormOutput", "Text.SplitAny(t, ws)", M_PAIR_GUARD + " then 499 else 500", "fxAsciiUpper(cut)")
    t = u16(m_safe_text(s))
    collapsed = " ".join(p for p in m_split_any(t, M_WS) if p != "")
    if len(collapsed) > 500:
        collapsed = collapsed[:499] if m_pair_at(collapsed, 499) else collapsed[:500]
    return from_u16(m_ascii_upper(collapsed))


def m_cve_list(value):
    anchor("fxCVEList", "each Text.Length(_) >= 13", 'head = "CVE-" and List.Count(parts) = 2', 'Comparer.Ordinal), "; ")')
    toks = [t for t in m_split_any(u16(m_safe_text(value)), G._A26B_CVE_DELIMS) if len(t) >= 13]
    vals = []
    for t in toks:
        head = t[:4].replace("c", "C").replace("v", "V").replace("e", "E")
        parts = t[4:].split("-")
        dig = lambda x: x != "" and all("0" <= c <= "9" for c in x)
        if head == "CVE-" and len(parts) == 2 and len(parts[0]) == 4 and dig(parts[0]) and len(parts[1]) >= 4 and dig(parts[1]):
            vals.append("CVE-" + t[4:])
    return "; ".join(sorted(set(from_u16(v) for v in vals)))


def m_cve_provenance(r):
    anchor("qry_NormalizedSource", 'cve0 = fxCVEList(fxFirstField(r,{"CVE","CVE ID","CVE_ID"})),',
           'cve = if cve0 <> "" then cve0 else inspectorCve',
           'inspectorId <> "" and inspector',
           'if cve <> "" then "" else fxCVEList(Text.Combine(List.Transform({"Name","Title","Finding ID","Vulnerability Id","Cross References","Description","Synopsis"}, (nm) => fxFirstField(r,{nm}))," "))',
           'cveSource = if cve <> "" then "Scanner" else if referencedCves0 <> "" then "Referenced in text" else ""',
           'CVE=cve, #"Referenced CVEs"=referencedCves, #"CVE Source"=cveSource')
    c0 = m_cve_list(m_first_field(r, ["CVE", "CVE ID", "CVE_ID"]))
    if c0:
        return c0, "", "Scanner"
    vid = m_first_field(r, ["Vulnerability Id"])
    if vid:
        rt = m_ascii_upper(m_first_field(r, ["Resource Type"]))
        anchor("fxA27KIsInspector", 'schema = V({"Resource ID"}) <> "" and V({"Vulnerability Id","Vendor Severity"}) <> ""',
               'or schema or Text.Contains(ctx," AWS INSPECTOR ") or Text.Contains(ctx," AMAZON INSPECTOR ")')
        ctx = m_words(" ".join(m_first_field(r, names) for names in G._A27K_VENDOR_HINT_FIELDS))
        schema = (m_first_field(r, ["Resource ID"]) and m_first_field(r, ["Vulnerability Id", "Vendor Severity"])
                  and m_first_field(r, G._A27K_INSPECTOR_SCHEMA_FIELDS))
        if rt in ("AWS_ECR_CONTAINER_IMAGE", "AWS_LAMBDA_FUNCTION", "AWS_EC2_INSTANCE") or schema or " AWS INSPECTOR " in ctx or " AMAZON INSPECTOR " in ctx:
            icve = m_cve_list(vid)
            if icve:
                return icve, "", "Scanner"
    refs = m_cve_list(" ".join(m_first_field(r, [n]) for n in ["Name", "Title", "Finding ID", "Vulnerability Id", "Cross References", "Description", "Synopsis"]))
    if len(refs) > G.XL_CELL_LIMIT:
        # Native M cap contract: longest whole entries fitting, then the omitted-count marker.
        entries = refs.split("; ")
        for k in range(len(entries) - 1, -1, -1):
            txt = "; ".join(entries[:k] + [f"... (+{len(entries)-k} more)"])
            if len(txt) <= G.XL_CELL_LIMIT:
                refs = txt
                break
    return "", refs, "Referenced in text" if refs else ""


def m_cve(r):
    return m_cve_provenance(r)[0]


def m_run(x, p, allowed):
    if p >= len(x):
        return 0
    n = 0
    while p + n < len(x) and x[p + n] in allowed:
        n += 1
    return n


def m_match(u):
    D, A = "0123456789", "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    at = lambda x, p: x[p] if 0 <= p < len(x) else ""
    cci = m_run(u, 4, D) if u.startswith("CCI-") else 0
    sv0 = m_run(u, 3, D) if u.startswith("SV-") else 0
    svr = m_run(u, 4 + sv0, D) if sv0 > 0 and at(u, 3 + sv0) == "R" else 0
    svl0 = 3 + sv0 + (1 + svr if svr > 0 else 0)
    svl = (svl0 + (5 if svl0 + 5 <= len(u) and u[svl0:svl0 + 5] == "_RULE" else 0)) if sv0 > 0 else 0
    v = m_run(u, 2, D) if u.startswith("V-") else 0
    srg_seg = u[4:4 + m_run(u, 4, A + "-")].rstrip("-") if u.startswith("SRG-") else ""
    srg = 4 + len(srg_seg) if srg_seg and any(c in D for c in srg_seg) else 0
    sql_d = m_run(u, 3, D) if u.startswith("SQL") else 0
    sql_dd = m_run(u, 7 + sql_d, D) if 1 <= sql_d <= 2 and at(u, 3 + sql_d) == "-" and m_run(u, 4 + sql_d, A) == 2 and at(u, 6 + sql_d) == "-" else 0
    sql = 7 + sql_d + sql_dd if 4 <= sql_dd <= 8 else 0
    ora_seg = u[5:5 + m_run(u, 5, A + "-")].rstrip("-") if len(u) >= 5 and u.startswith("O") and m_run(u, 1, D) == 2 and u[3:5] == "C-" else ""
    ora = 5 + len(ora_seg) if ora_seg and any(c in D for c in ora_seg) else 0
    nocce_seg = u[6:6 + m_run(u, 6, A + "_.-")].rstrip(".-_") if u.startswith("NOCCE:") else ""
    nocce = 6 + len(nocce_seg) if nocce_seg else 0
    nist_d = m_run(u, 3, D) if u.find("-") == 2 and u[:2] in G._A26B_NIST else 0
    nist_e = m_run(u, 4 + nist_d, A + ".") if nist_d > 0 and at(u, 3 + nist_d) == "(" else 0
    nist = 0 if nist_d == 0 else (5 + nist_d + nist_e if nist_e > 0 and at(u, 4 + nist_d + nist_e) == ")" else 3 + nist_d)
    cands = [(1, 4 + cci if 4 <= cci <= 8 else 0), (2, svl), (3, 2 + v if 4 <= v <= 8 else 0), (4, srg), (5, sql), (6, ora), (7, nocce), (8, nist)]
    return next((c for c in cands if c[1] > 0), (99, 0))


def m_control_from_text(value):
    anchor("fxControlFromText", "Text.Length(_) <= 64 and (Text.Contains(_, \"-\") or Text.Contains(_, \":\"))",
           'Text.Range(u, svL0, 5) = "_RULE"', 'Text.Select(tail, {")",".",":","!","?"}) = tail', "List.Min(List.Transform(parsed, each _{0}))")
    toks = [t for t in m_split_any(u16(m_safe_text(value)), G._A26B_CONTROL_DELIMS) if t != "" and len(t) <= 64 and ("-" in t or ":" in t)]
    parsed = []
    for tok in toks:
        body = tok.lstrip("(")
        u = m_ascii_upper(body)
        prio, n = m_match(u)
        tail = u[n:]
        if prio < 99 and all(c in ").:!?" for c in tail):
            parsed.append((prio, body[:n]))
    if not parsed:
        return ""
    p = min(x[0] for x in parsed)
    return from_u16(next(x[1] for x in parsed if x[0] == p))


M_CONTROL_FIELDS = ["Control Reference", "Rule ID", "STIG ID", "CCI", "CCI ID", "Control ID", "Control Number",
                    "Vuln ID", "Requirement ID", "Check ID", "Rule_ID", "Stigid", "Vuln_ID"]
M_CROSS = ["Cross References", "CrossReferences", "CCI Reference", "References", "Ref", "Security Control"]


def m_parse_control(r):
    anchor("qry_NormalizedSource", 'rawControl = fxFirstField(r,{"Control Reference","Rule ID","STIG ID","CCI","CCI ID","Control ID","Control Number","Vuln ID","Requirement ID","Check ID","Rule_ID","Stigid","Vuln_ID"}),')
    anchor("fxParseControlReference", "direct = fxControlFromText(rawControl)", '"Ref","Security Control"', '{"Synopsis","Plugin Name","Name","Description","Check Text"}')
    for names in (M_CONTROL_FIELDS, M_CROSS, ["Plugin Output", "Plugin Text", "Evidence", "Output", "Finding Details", "Actual Value"],
                  ["Synopsis", "Plugin Name", "Name", "Description", "Check Text"]):
        c = m_control_from_text(m_first_field(r, names))
        if c:
            return c
    return ""


def m_words(x):
    return " " + " ".join(p for p in m_split_any(m_ascii_upper(x), G._A26B_WORD_DELIMS) if p) + " "


def m_provenance(r):
    p = Q["fxDetectProvenance"]
    assert '"SourcePath"' not in p
    anchor("fxDetectProvenance", 'V({"SourceFile"}),\n        V({"Scanner","Scanner Name","Tool","Product"}),',
           'Text.Contains(context, " " & _ & " ")', "validControl = if control1 <> \"\" then control1 else fxControlFromText(V(")
    for h in G._A26B_COMP_HINTS + G._A26B_APP_HINTS + G._A26B_VULN_HINTS:
        assert f'"{h}"' in p
    V = lambda names: m_first_field(r, names)
    explicit = m_ascii_upper(V(["Source Family", "SourceFamily", "Scan Family"]))
    ctx = m_words(" ".join([V(["SourceFile"]), V(["Scanner", "Scanner Name", "Tool", "Product"]), V(["Scan Type", "ScanType", "Type", "Report Type"]),
                            V(["Policy", "Policy Name", "Profile", "Benchmark"]), V(["Family", "Plugin Family"])]))
    has = lambda hs: any(" " + h + " " in ctx for h in hs)
    comp_values = sum(1 for n in (["Compliance Result", "XCCDF Result"], ["Rule Title", "STIG Rule Title"], ["Check Text"], ["Fix Text", "STIG Fix Text"], ["STIG ID"], ["CCI", "CCI ID"], ["Rule ID"]) if V(n))
    c1 = m_control_from_text(V(["Control Reference", "Rule ID", "STIG ID", "CCI", "CCI ID", "Control ID", "Control Number", "Requirement ID", "Check ID"]))
    valid = c1 or m_control_from_text(V(M_CROSS))
    app_values = sum(1 for n in (["Project", "Project Name"], ["Repository", "Repo"], ["Application URL"], ["Code Location"], ["CWE"], ["Endpoint"], ["Line Number"]) if V(n))
    app_strong = any(V(n) for n in (["Project", "Project Name"], ["Repository", "Repo"], ["Application URL"], ["Code Location"], ["CWE"]))
    if explicit in ("COMPLIANCE", "STIG", "SCAP"):
        return "Compliance"
    if explicit in ("APPLICATION", "APPSEC", "SAST", "DAST", "IAST", "SCA", "XAST", "APPLICATION SECURITY"):
        return "Application Security"
    if explicit in ("VULNERABILITY", "VULN", "ACAS", "NESSUS", "VULNERABILITY SCANNER"):
        return "Vulnerability Scanner"
    if has(G._A26B_COMP_HINTS):
        return "Compliance"
    if has(G._A26B_APP_HINTS):
        return "Application Security"
    if has(G._A26B_VULN_HINTS):
        return "Vulnerability Scanner"
    if valid or comp_values >= 2:
        return "Compliance"
    if app_values >= 2 and app_strong:
        return "Application Security"
    if V(["Plugin ID", "Plugin", "Plugin_ID", "PluginID", "Nessus Plugin ID", "ACAS Plugin ID"]) and V(["CVE", "CVE ID", "Plugin Output", "Risk Factor", "Risk", "Severity", "Solution", "Steps to Remediate"]):
        return "Vulnerability Scanner"
    return "Unknown"


def m_severity(v):
    anchor("fxNormalizeSeverity", 'else if Text.Contains(s,"INFO") or s = "NONE" then "Info"', 'else if s = "4" then "Critical"', 'else if s = "0" then "Info"')
    s = m_ascii_upper(m_safe_text(v))
    for w, out in (("CRITICAL", "Critical"), ("HIGH", "High"), ("MED", "Medium"), ("LOW", "Low")):
        if w in s:
            return out
    if "INFO" in s or s == "NONE":
        return "Info"
    return {"4": "Critical", "3": "High", "2": "Medium", "1": "Low", "0": "Info"}.get(s, "Unknown")


def m_severity_note(v):
    anchor("fxSeverityNote", '"Severity from number " & s & " (Tenable 0#(2013)4 scale)"', '"Severity None read as Info"')
    s = m_ascii_upper(m_safe_text(v))
    if any(w in s for w in ("CRITICAL", "HIGH", "MED", "LOW", "INFO")):
        return ""
    if s in ("0", "1", "2", "3", "4"):
        return f"Severity from number {s} (Tenable 0\u20134 scale)"
    return "Severity None read as Info" if s == "NONE" else ""


def m_split_join(values):
    # a27b: markers are summed into one final marker and the join is capped (full port: tests/test_a27b_parity_emulated_m.py)
    anchor("fxSplitJoin", 'Text.Split(fxSafeText(_), ";")', 'IsMarker = (p as text) as logical => Text.StartsWith(p, "... (+")',
           'entries = List.Sort(List.Distinct(List.Select(parts, each not IsMarker(_))), Comparer.Ordinal)', 'fxJoinCappedPlus(entries, extra)')
    parts = [m_safe_text(p) for v in values for p in m_safe_text(v).split(";")]
    entries = sorted({p for p in parts if p and not p.startswith("... (+")}, key=lambda x: x.encode("utf-16-be", "surrogatepass"))
    assert not any(p.startswith("... (+") for p in parts), "no markers expected in this port's inputs"
    return "; ".join(entries)


def m_canonical_table(cols, rows):
    """EMUL of the schema-level header resolution at the top of qry_NormalizedSource."""
    n = Q["qry_NormalizedSource"]
    for frag in ("HdrCanon = Record.FromList(", "DupTargets = List.Select(List.Distinct(SrcTargets)",
                 'List.First(List.Select(List.Transform(cols, (c) => Record.Field(row, c)), (v) => fxSafeText(v) <> ""), "")',
                 "Src = if List.IsEmpty(Singles) then Merged else Table.RenameColumns(Merged, Singles),\n    Records = Table.ToRecords(Src),",
                 "HdrCopy = (c as text) as number", "if ca <> cb then Value.Compare(ca, cb) else if ea <> eb then Value.Compare(ea, eb) else Comparer.Ordinal(a, b)"):
        assert frag in n, frag
    i = n.index("HdrCanon = Record.FromList(") + len("HdrCanon = Record.FromList(")
    names_txt, keys_txt = n[i:n.index("),\n", i)].split("}, {")
    import re
    names = re.findall(r'"((?:[^"]|"")*)"', names_txt)
    keys = re.findall(r'"((?:[^"]|"")*)"', keys_txt)
    canon = dict(zip(keys, names))
    lower = lambda x: "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in x)
    collapse = lambda x: " ".join(p for p in m_split_any(x, M_WS) if p)

    def base(k):
        L = len(k)
        if L >= 3 and k[-1].isdigit() and k[-1] in "0123456789" and k[-2] in "._":
            return k[:-2]
        if L >= 4 and k[-1] in "0123456789" and k[-2] in "0123456789" and k[-3] in "._":
            return k[:-3]
        return ""

    def target(c):
        k = lower(collapse(c))
        if k in canon:
            return canon[k]
        b = collapse(base(k))
        return canon[b] if b and b in canon else c

    targets = [target(c) for c in cols]
    dups = [t for t in dict.fromkeys(targets) if targets.count(t) > 1]
    out_rows = []
    for r in rows:
        o = {}
        for c, t in zip(cols, targets):
            if t not in dups:
                o[t] = r.get(c)
        for t in dups:
            # a27b (B05): HdrCopy, exact spelling, ordinal name -- never column order
            def copy(c):
                k = lower(collapse(c))
                if k in canon:
                    return 0
                if len(k) >= 3 and k[-1] in "0123456789" and k[-2] in "._":
                    return int(k[-1])
                if len(k) >= 4 and k[-1] in "0123456789" and k[-2] in "0123456789" and k[-3] in "._":
                    return int(k[-2:])
                return 99
            ranked = sorted((c for c, tt in zip(cols, targets) if tt == t), key=lambda c: (copy(c), 0 if c == t else 1, c.encode("utf-16-be", "surrogatepass")))
            vals = [r.get(c) for c in ranked if m_safe_text(r.get(c))]
            o[t] = vals[0] if vals else ""
        out_rows.append(o)
    return out_rows


def py_norm(rows):
    return G.normalize_rows([dict(r) for r in rows], {}, {})


# ---------------------------------------------------------------------------------------------
# Mirror corpus: the emulated M fields equal the Python lane on every row, so mirror routing holds
# ---------------------------------------------------------------------------------------------
def _mirror_rows():
    rows, cols = [], []
    with zipfile.ZipFile(ROOT / "testdata" / "FORGE_PROD_MIRROR_Run01.zip") as z:
        for name in sorted(n for n in z.namelist() if n.lower().endswith(".csv")):
            text = z.read(name).decode("utf-8-sig")
            for i, r in enumerate(csv.DictReader(io.StringIO(text, newline="")), start=2):
                r = dict(r)
                r.update({"SourceFile": pathlib.PurePosixPath(name).name, "SourcePath": r"C:\ACAS\STIG_Work\SCC", "SourceRow": i})
                for c in r:
                    if c not in cols:
                        cols.append(c)
                rows.append(r)
    return cols, rows


def test_mirror_corpus_same_in_both_lanes_and_counts_unchanged():
    cols, raw = _mirror_rows()
    assert len(raw) == 10923
    m_rows = m_canonical_table(cols, [{c: r.get(c) for c in cols} for r in raw])
    assert all(set(k for k in m if m[k] is not None) <= set(cols) for m in m_rows), "a mirror header was renamed"
    py = py_norm(raw)  # SourcePath deliberately says STIG/SCC: it must not matter any more
    for r, m, p in zip(raw, m_rows, py):
        assert (p["CVE"], p["Referenced CVEs"], p["CVE Source"]) == m_cve_provenance(m)
        assert p["Control Reference"] == m_parse_control(m)
        assert p["SourceProvenance"] == m_provenance(m)
        assert p["Severity"] == m_severity(m_first_field(m, ["Severity", "Risk", "Risk Factor"]))
        assert p["Flags"] == "" == m_severity_note(m_first_field(m, ["Severity", "Risk", "Risk Factor"]))
        assert p["POAMRowKey"].endswith("|POAM|" + m_norm_output(m_first_field(m, ["Plugin Output", "Plugin Text", "Evidence", "Output", "Finding Details", "Actual Value", "Details"])))
    data = G.make_tables_lite(py, [])
    assert [len(data[k]) for k in ("Vulnerability POAM", "Compliance POAM", "Compliance Baseline", "Needs Classification")] == [560, 123, 97, 0]


# ---------------------------------------------------------------------------------------------
# 1. D3: unclassified Critical/High
# ---------------------------------------------------------------------------------------------
def _bare(sev, **kw):
    r = {"Severity": sev, "Name": "Unlabelled finding", "Host": "h9", "IP Address": "192.0.2.9", "First Observed": "2026-01-01",
         "SourceFile": "export.csv", "SourcePath": r"C:\Data", "SourceRow": 2}
    r.update(kw)
    return r


@pytest.mark.parametrize("sev", ["Critical", "High"])
def test_unclassified_critical_high_go_to_vulnerability_poam_flagged(sev):
    n = py_norm([_bare(sev)])[0]
    assert (n["ExpectedRoute"], n["RouteStatus"], n["FindingType"]) == ("Vulnerability POAM", "Routed", "Unclassified")
    assert n["DueDate"] == "2026-01-22"
    assert n["Flags"] == "Unclassified \u2013 no Plugin ID"
    data = G.make_tables_lite([n], [])
    assert data["Needs Classification"] == []
    assert data["Vulnerability POAM"][0]["Flags"] == "Unclassified \u2013 no Plugin ID"
    anchor("qry_NormalizedSource",  # a27b: the D3 decision table (tests/test_a27b_routing_d3.py has the full matrix)
           'unclassified = List.Contains({"Critical","High"}, sev) and noId and not blank,',
           'family = if blank then "Informational" else if unclassified then "Vulnerability" else if needsClass then "Unknown" else family0,',
           'if expected="Vulnerability POAM" and plugin0="" and cve="" then "Unclassified #(2013) no Plugin ID"')


@pytest.mark.parametrize("sev", ["Medium", "Low"])
def test_unclassified_medium_and_below_stay_on_needs_classification(sev):
    n = py_norm([_bare(sev)])[0]
    assert n["RouteStatus"] == "Needs Classification" and n["Flags"] == ""
    assert G.make_tables_lite([n], [])["Needs Classification"] == [n]


def test_high_with_cve_but_no_plugin_is_not_unclassified():
    n = py_norm([_bare("High", CVE="CVE-2024-12345")])[0]
    assert n["SourceFamily"] == "Vulnerability" and n["Flags"] == ""


def test_needs_classification_sheet_visible_and_flags_on_every_poam():
    assert "Needs Classification" in G.VISIBLE_SHEETS and "Needs Classification" not in G.HIDDEN_SHEETS
    for h in (G.VULN_HEADERS, G.COMP_HEADERS, G.APP_HEADERS, G.NEEDS_CLASS_HEADERS):
        assert h.index("Flags") == h.index("FindingKey") - 1
    for qn in ("qry_VulnerabilityPOAM", "qry_CompliancePOAM", "qry_ApplicationPOAM", "qry_NeedsClassification"):
        assert '"Flags","FindingKey"' in Q[qn]
    assert 'nm = "Needs Classification"' not in G.vba_standard_module().split("IsOperatorSheet")[0]


# ---------------------------------------------------------------------------------------------
# 2. CVE list (H1, M1, M2)
# ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("cell", ["cve-2021-2222, CVE-2021-1111", "CVE-2021-1111;CVE-2021-2222;cve-2021-1111", "CVE-2021-2222\nCVE-2021-1111"])
def test_multi_cve_column_same_cve_and_key_in_both_lanes(cell):
    r = vuln("700001", "High")
    r["CVE"] = cell
    p = py_norm([r])[0]
    assert p["CVE"] == m_cve(r) == "CVE-2021-1111; CVE-2021-2222"
    assert p["FindingKey"] == "Vulnerability|700001|CVE-2021-1111; CVE-2021-2222|High|Plugin 700001"


def test_cve_from_text_is_reference_only_and_has_no_trailing_punctuation():
    r = vuln("700002", "High")
    r["CVE"] = ""
    r["Description"] = "Fixes a flaw (CVE-2021-1234)."
    p = py_norm([r])[0]
    assert (p["CVE"], p["Referenced CVEs"], p["CVE Source"]) == m_cve_provenance(r) == ("", "CVE-2021-1234", "Referenced in text")


def test_cve_only_in_plugin_output_same_in_both_lanes():
    r = vuln("700003", "Info")
    r["CVE"] = ""
    r["Plugin Output"] = "Missing patch for CVE-2020-0001"
    p = py_norm([r])[0]
    assert p["CVE"] == m_cve(r) == ""
    assert p["SourceFamily"] == "Informational"


def test_cve_cell_without_a_cve_keeps_text_as_reference_only():
    r = vuln("700009", "High")
    r["CVE"] = "N/A"
    r["Cross References"] = "CVE:CVE-2022-0001, IAVA:2022-A-0001"
    p = py_norm([r])[0]
    assert (p["CVE"], p["Referenced CVEs"], p["CVE Source"]) == m_cve_provenance(r) == ("", "CVE-2022-0001", "Referenced in text")


# ---------------------------------------------------------------------------------------------
# 3. Compliance Baseline (H3)
# ---------------------------------------------------------------------------------------------
def _two_passing_outputs():
    return py_norm([comp("900010", "Low", "PASSED", output="Value=2", host="h2", ip="10.0.0.2"),
                    comp("900010", "Low", "PASSED", output="Value=1", host="h1", ip="10.0.0.1")])


def test_baseline_keeps_every_passing_host_python():
    base = G.make_tables_lite(_two_passing_outputs(), [])["Compliance Baseline"]
    assert len(base) == 1
    assert base[0]["Host (IP)"] == "h1 (10.0.0.1); h2 (10.0.0.2)"
    assert base[0]["SourceRowCount"] == 2
    assert base[0]["Plugin Output"] == "Value=2"  # first non-empty, as in M


def m_compliance_baseline(current_grouped, seed):
    """EMUL of the final regroup in qry_ComplianceBaseline (seed rows first, then current)."""
    b = Q["qry_ComplianceBaseline"]
    for frag in ('Combined = Table.Combine({Table.AddColumn(SeedColumns,"_ScannerCurrent",each false,type logical), Table.AddColumn(CurrentColumnsTyped',
                 'WithKey = Table.AddColumn(Clean, "_BaselineKey", each if fxSafeText(fxRecordFieldOrDefault(_,"FindingKey",""))<>""',
                 '{"Host (IP)", each fxSplitJoin(_,"Host (IP)"), type text}', '{"EvidenceVariantKeyList", each fxSplitJoin(_,"EvidenceVariantKeyList"), type text}',
                 '{"POAMRowKey", each fxFirstText(_,"POAMRowKey"), type text}', '{"Plugin Output", each fxFirstText(_,"Plugin Output"), type text}',
                 'List.Sum(List.Transform(fxSafeColumn(_,"SourceRowCount"), each try Number.From(_) otherwise 0))'):
        assert frag in b, frag
    groups = defaultdict(list)
    for r in list(seed) + list(current_grouped):
        if not (m_safe_text(r.get("FindingKey")) or m_safe_text(r.get("Control Reference")) or m_safe_text(r.get("Compliance Title"))):
            continue
        k = m_safe_text(r.get("FindingKey")) or "|".join(m_safe_text(r.get(c)) for c in ("Plugin ID", "Control Reference", "Compliance Title"))
        groups[k].append(r)
    first = lambda g, c: next((m_safe_text(x.get(c)) for x in g if m_safe_text(x.get(c))), "")
    return [{"FindingKey": first(g, "FindingKey"), "POAMRowKey": first(g, "POAMRowKey"), "Plugin Output": first(g, "Plugin Output"),
             "Host (IP)": m_split_join(x.get("Host (IP)") for x in g), "EvidenceVariantKeyList": m_split_join(x.get("EvidenceVariantKeyList") for x in g),
             "SourceRowCount": sum(int(x.get("SourceRowCount") or 0) for x in g)} for g in groups.values()]


def test_baseline_rows_same_in_both_lanes():
    norm = _two_passing_outputs()
    current = [r for r in G.aggregate([r for r in norm if r["ExpectedRoute"] == "Compliance Baseline"], G.BASELINE_HEADERS, "BASE")]
    seed = [{"FindingKey": norm[0]["FindingKey"], "POAMRowKey": "old-key", "Plugin Output": "Value=0", "Host (IP)": "h0 (10.0.0.9); h3 (10.0.0.3)",
             "Control Reference": norm[0]["Control Reference"], "SourceRowCount": 1, "EvidenceVariantKeyList": ""}]
    py = G.merge_baseline_rows(seed, current)
    m = m_compliance_baseline(current, seed)
    cols = ("FindingKey", "POAMRowKey", "Plugin Output", "Host (IP)", "EvidenceVariantKeyList", "SourceRowCount")
    assert [{c: r[c] for c in cols} for r in py] == m
    assert py[0]["Host (IP)"] == "h0 (10.0.0.9); h1 (10.0.0.1); h2 (10.0.0.2); h3 (10.0.0.3)" and py[0]["SourceRowCount"] == 3


# ---------------------------------------------------------------------------------------------
# 4. Provenance and control tokens (H4, H5, M3)
# ---------------------------------------------------------------------------------------------
def _sc_vuln_row(**kw):
    r = {"Plugin": "12345", "Plugin Name": "Microsoft SQL Server Unsupported Version", "Family": "Databases",
         "Severity": "High", "IP Address": "10.0.0.5", "DNS Name": "db1", "Plugin Text": "Installed version : 2008",
         "Synopsis": "The remote host runs Microsoft SQL Server 2016-based builds", "Description": "Microsoft SQL Server is unsupported.",
         "CVE": "", "SourceFile": "export.csv", "SourcePath": r"C:\Data\Run01"}
    r.update(kw)
    return r


def test_word_sql_is_not_a_control_reference():
    r = _sc_vuln_row()
    p = py_norm([r])[0]
    assert p["Control Reference"] == m_parse_control(r) == ""
    assert p["SourceProvenance"] == m_provenance(r) == "Vulnerability Scanner"
    assert p["ExpectedRoute"] == "Vulnerability POAM"


@pytest.mark.parametrize("path", [r"C:\Users\isso\STIG_Work\Run01", r"C:\ACAS\SCC\Compliance", r"D:\SCAP benchmark exports"])
def test_install_folder_name_does_not_change_family(path):
    r = _sc_vuln_row(SourcePath=path)
    p = py_norm([r])[0]
    assert p["SourceFamily"] == "Vulnerability" and p["SourceProvenance"] == m_provenance(r)


def test_hint_words_not_substrings():
    r = _sc_vuln_row(SourceFile="SCCM_patch_report.csv")
    assert py_norm([r])[0]["SourceProvenance"] == m_provenance(r) == "Vulnerability Scanner"


def test_control_reference_choice_same_in_both_lanes():
    r = comp("900020", "High", "FAILED")
    for k in ("Rule ID", "STIG ID", "CCI"):
        r[k] = ""
    r["Plugin Output"] = "Checked V-123456 per CCI-000366"
    assert py_norm([r])[0]["Control Reference"] == m_parse_control(r) == "CCI-000366"


@pytest.mark.parametrize("text,expected", [
    ("SV-230221r743913_rule", "SV-230221r743913_rule"), ("(V-220706).", "V-220706"), ("SRG-OS-000480-GPOS-00227", "SRG-OS-000480-GPOS-00227"),
    ("SQL6-D0-000100", "SQL6-D0-000100"), ("SQL2016-based", ""), ("O19C-00-000100", "O19C-00-000100"), ("OBSOLETE-C-1", ""),
    ("noCCE:abc_1.", "noCCE:abc_1"), ("AC-2(1),", "AC-2(1)"), ("IA-5(1", ""), ("V-123", ""), ("CCI-000366:", "CCI-000366"),
    ("XV-123456", ""), ("V-1234abc", ""), ("cci-000366", "cci-000366"),
])
def test_control_grammar_same_in_both_lanes(text, expected):
    assert G._a26b_control_from_text(text) == m_control_from_text(text) == expected


# ---------------------------------------------------------------------------------------------
# 5. Severity (D4, H6)
# ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("raw,expected,note", [
    ("0", "Info", "Severity from number 0 (Tenable 0\u20134 scale)"), ("1", "Low", "Severity from number 1 (Tenable 0\u20134 scale)"),
    ("2", "Medium", "Severity from number 2 (Tenable 0\u20134 scale)"), ("3", "High", "Severity from number 3 (Tenable 0\u20134 scale)"),
    ("4", "Critical", "Severity from number 4 (Tenable 0\u20134 scale)"), ("None", "Info", "Severity None read as Info"),
    ("5", "Unknown", ""), ("high", "High", ""), ("Informational", "Info", ""),
])
def test_severity_words_first_tenable_numbers_fallback(raw, expected, note):
    assert G.normalize_severity(raw) == m_severity(raw) == expected
    assert G._a26b_severity_note(raw) == m_severity_note(raw) == note


def test_severity_fallback_row_is_flagged_and_routed():
    r = vuln("700010", "2")
    r.pop("Risk Factor")
    p = py_norm([r])[0]
    assert p["Severity"] == "Medium" and p["Flags"] == "Severity from number 2 (Tenable 0\u20134 scale)"
    assert G.make_tables_lite([p], [])["Vulnerability POAM"][0]["Flags"] == p["Flags"]
    c = comp("900030", "None", "PASSED")
    assert py_norm([c])[0]["ExpectedRoute"] == "Compliance Baseline"


# ---------------------------------------------------------------------------------------------
# 6. Header resolution (M4, L1, L4)
# ---------------------------------------------------------------------------------------------
def _m_lane_row(raw):
    cols = list(raw)
    return m_canonical_table(cols, [raw])[0]


@pytest.mark.parametrize("rename", [("Severity", "severity "), ("Plugin Output", "Plugin  Output"), ("Plugin ID", "PLUGIN ID"),
                                    ("IP Address", "\u00a0ip address")])
def test_header_case_and_whitespace_same_in_both_lanes(rename):
    old, new = rename
    r = vuln("700004", "High")
    r[new] = r.pop(old)
    r.pop("Risk Factor")
    p = py_norm([r])[0]
    m = _m_lane_row(r)
    assert old in m and new not in m
    assert p["Severity"] == m_severity(m_first_field(m, ["Severity", "Risk", "Risk Factor"])) == "High"
    assert p["Plugin ID"] == "700004" and p["IP"] == "10.0.0.1"


def test_duplicate_header_copies_merge_first_non_empty(tmp_path):
    f = tmp_path / "dup.csv"
    f.write_text("Plugin ID,Severity,Plugin Output,Plugin Output,Host\n701,High,,REAL OUTPUT,h1\n702,High,FIRST,SECOND,h2\n", encoding="utf-8")
    raw, _ = G.load_source_rows(tmp_path)
    assert "Plugin Output_1" in raw[0]
    p = py_norm(raw)
    assert [x["Plugin Output"] for x in p] == ["REAL OUTPUT", "FIRST"]
    for suffix in ("_1", ".1"):  # whichever way Power Query names the copy
        m = _m_lane_row({"Plugin ID": "701", "Plugin Output": "", "Plugin Output" + suffix: "REAL OUTPUT"})
        assert m["Plugin Output"] == "REAL OUTPUT"
    m = _m_lane_row({"Plugin Output.1": "", "Plugin Output.2": "REAL OUTPUT"})
    assert m == {"Plugin Output": "REAL OUTPUT"}


@pytest.mark.parametrize("field,value", [("Date", "2026-01-01"), ("IPv4", "10.9.9.9"), ("Details", "detail text"), ("State", "In Progress")])
def test_alias_lists_same_in_both_lanes(field, value):
    anchor("qry_NormalizedSource", '"Scan Date","Date"}', '"Host IP","IPv4"}', '"Actual Value","Details"}', '"Result","State"}')
    r = vuln("700005", "High")
    for k in ("First Observed", "IP Address", "Plugin Output"):
        r.pop(k)
    r[field] = value
    p = py_norm([r])[0]
    if field == "Date":
        assert p["DueDate"] == "2026-01-22"
    elif field == "IPv4":
        assert p["IP"] == value
    elif field == "Details":
        assert p["Plugin Output"] == value
    else:
        assert p["Status"] == "In Progress"


def test_every_m_alias_has_one_canonical_spelling_in_its_list():
    import re
    lists = []
    for t in Q.values():
        lists += [re.findall(r'"([^"]*)"', m.group(1)) for m in re.finditer(r'fxFirstField\(r\s*,\s*\{([^{}]*)\}', t)]
        lists += [re.findall(r'"([^"]*)"', m.group(1)) for m in re.finditer(r'\bV\(\{([^{}]*)\}', t)]
    assert len(lists) > 50
    for names in lists:
        for nm in names:
            if nm in ("SourceFile", "SourcePath", "SourceRow"):
                continue
            target = G._a26b_header_target(nm)
            assert target in names, (nm, target, names)


# ---------------------------------------------------------------------------------------------
# 7. Key upper-casing (M5)
# ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("output", ["Value:\u00a0enabled", "Line1\x0bLine2", "Page1\x0cPage2", "Stra\u00dfe gesetzt",
                                    "A\u2003B", "x" * 499 + "\U0001F600", "caf\u00e9 \u0131i", "y" * 600])
def test_poam_output_key_same_in_both_lanes(output):
    assert G.norm_output(output) == m_norm_output(output)


def test_finding_key_title_cut_same_in_both_lanes():
    anchor("fxMakeFindingKey", M_PAIR_GUARD + " then 179 else 180")
    title = "t" * 179 + "\U0001F600tail"
    r = vuln("700011", "High")
    r["Plugin Name"] = r["Synopsis"] = title
    assert py_norm([r])[0]["FindingKey"].endswith("|" + "t" * 179)


def test_static_build_unclassified_high_on_vuln_poam_and_needs_classification_visible(tmp_path):
    import subprocess
    from openpyxl import load_workbook
    from test_rules import GEN, static_workbook, write_csv
    inp = tmp_path / "in"
    out = tmp_path / "out"
    inp.mkdir()
    hdr = ["Severity", "Name", "Host", "IP Address", "First Observed"]
    write_csv(inp / "unlabelled.csv", hdr, [{"Severity": "High", "Name": "No id high", "Host": "h1", "IP Address": "192.0.2.1", "First Observed": "2026-01-01"},
                                           {"Severity": "Medium", "Name": "No id medium", "Host": "h2", "IP Address": "192.0.2.2", "First Observed": "2026-01-01"}])
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(inp), "--out-dir", str(out), "--run-id", "T26B",
                        "--environment", "TEST", "--static-only"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    wb = load_workbook(static_workbook(out), data_only=True)
    try:
        assert wb["Needs Classification"].sheet_state == "visible"
        def rows(name):
            vals = list(wb[name].values)
            return [dict(zip(vals[0], v)) for v in vals[1:] if any(x is not None for x in v)]
        vul = rows("Vulnerability POAM")
        assert [(x["Synopsis"], x["Flags"], str(x["DueDate"])[:10]) for x in vul] == [("No id high", "Unclassified \u2013 no Plugin ID", "2026-01-22")]
        assert [x["Synopsis"] for x in rows("Needs Classification")] == ["No id medium"]
    finally:
        wb.close()
