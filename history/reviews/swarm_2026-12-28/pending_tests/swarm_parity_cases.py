"""Swarm review 2026-12-28 (worker: parity_rules). Python-vs-M parity and business-rule checks.

Every test here records a divergence or rule violation the A22 Dev corpus does not exercise
(ISO dates, single CVEs, ASCII text, one output per control, title-case headers, no seed, no
Manual State). They are EXPECTED TO FAIL until the generator is fixed. Do not "fix" them by
editing the assertions.

Two kinds of evidence:
  * PY   - the real Python lane (forge_lite functions), run directly.
  * EMUL - a line-by-line Python emulation of the generated M function. Each emulation first
           asserts that the M text it emulates is still present in build_pq_queries(), so a
           generator change that alters the M makes the anchor fail loudly instead of the test
           silently comparing against stale logic. Emulated results are not native-Excel proof.

Run: python3 -m pytest -q tests/test_swarm_parity.py
"""
import datetime as dt
import pathlib
import sys

import pytest

from test_rules import _load_generator, comp, vuln

G = _load_generator()
_argv = sys.argv
sys.argv = ["x"]
try:
    Q = G.build_pq_queries(pathlib.PureWindowsPath(r"C:\ACAS\Run01"), None)
finally:
    sys.argv = _argv


def anchor(query, *snippets):
    for s in snippets:
        assert s in Q[query], f"M anchor moved in {query}: {s!r} (re-check the emulation)"


# ---------------------------------------------------------------------------------------------
# EMUL: M primitives
# ---------------------------------------------------------------------------------------------
# .NET Char.IsWhiteSpace set (what Text.Trim removes). Python str.strip() also removes \x1c-\x1f.
_NET_WS = "\t\n\v\f\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"


def m_trim(s):
    return s.strip(_NET_WS)


def m_safe_text(v):
    return "" if v is None else m_trim(str(v))


def m_first_field(r, names):
    # Record.Field is exact and case-sensitive; no header trimming.
    for n in names:
        v = m_safe_text(r.get(n)) if n in r else ""
        if v:
            return v
    return ""


def m_upper(s):
    # .NET ToUpper is 1:1 per UTF-16 unit (no 'ß' -> 'SS' expansion).
    return "".join(c.upper() if len(c.upper()) == 1 else c for c in s)


def m_text_start(s, n):
    # Text.Start counts UTF-16 code units.
    b = s.encode("utf-16-le", "surrogatepass")[: 2 * n]
    return b.decode("utf-16-le", "ignore")


def m_norm_output(s):
    anchor("fxNormOutput", 'Text.Replace(Text.Replace(t, "#(cr)", " "), "#(lf)", " ")',
           'Text.Replace(noCr, "#(tab)", " ")', 'Text.Split(noTab, " ")', "Text.Start(clean, 500)")
    t = m_safe_text(s).replace("\r", " ").replace("\n", " ").replace("\t", " ")
    return m_text_start(m_upper(" ".join(p for p in t.split(" ") if p != "")), 500)


def m_first_cve(value):
    anchor("fxFirstCVE", 'Text.SplitAny(frag, " ,;#[]{}<>|"')
    txt = m_safe_text(value)
    pos = m_upper(txt).find("CVE-")
    if pos < 0:
        return ""
    frag = txt[pos:]
    delims = set(' ,;#[]{}<>|"\r\n\t')
    tok = ""
    for ch in frag:
        if ch in delims:
            break
        tok += ch
    return m_upper(m_trim(tok)) if m_upper(tok).startswith("CVE-") else ""


def m_cve(r):
    anchor("qry_NormalizedSource",
           'cve0 = fxFirstField(r,{"CVE","CVE ID","CVE_ID"})',
           'fxFirstCVE(Text.Combine({fxFirstField(r,{"Name","Title","Finding ID","Cross References"}), fxFirstField(r,{"Description","Plugin Output"})}," "))')
    cve0 = m_first_field(r, ["CVE", "CVE ID", "CVE_ID"])
    if cve0:
        return m_first_cve(cve0)
    return m_first_cve(" ".join([m_first_field(r, ["Name", "Title", "Finding ID", "Cross References"]),
                                 m_first_field(r, ["Description", "Plugin Output"])]))


_NIST = {"AC", "AT", "AU", "CA", "CM", "CP", "IA", "IR", "MA", "MP", "PE", "PL", "PM", "PS", "PT", "RA", "SA", "SC", "SI", "SR"}


def m_valid_control(value):
    anchor("fxValidControlReference", 'or Text.StartsWith(u,"SQL")', 'or Text.StartsWith(u,"SRG-")', "hits{0}")
    parts = [p for p in _split_any(m_safe_text(value), ' ,;#[]{}<>|"\'\r\n\t') if m_safe_text(p)]

    def digits(s):
        return s != "" and all("0" <= c <= "9" for c in s)

    for t in parts:
        u = m_upper(m_trim(t))
        dash = u.find("-")
        pfx = u[:dash] if dash > 0 else ""
        rest = u[dash + 1:] if dash > 0 else ""
        cci = u[4:] if u.startswith("CCI-") else ""
        vt = u[2:] if u.startswith("V-") else ""
        if ((u.startswith("CCI-") and digits(cci) and len(cci) >= 4) or u.startswith("SV-")
                or (u.startswith("V-") and digits(vt) and len(vt) >= 4) or u.startswith("SRG-")
                or u.startswith("SQL") or (u.startswith("O") and "C-" in u) or u.startswith("NOCCE:")
                or (pfx in _NIST and any(c.isdigit() for c in rest))):
            return t
    return ""


def _split_any(s, delims):
    out, cur = [], ""
    for ch in s:
        if ch in delims:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


def m_parse_control(r, raw):
    anchor("fxParseControlReference", 'if direct <> "" then direct else fxValidControlReference(fieldsText)')
    direct = m_valid_control(raw)
    if direct:
        return direct
    cross = m_first_field(r, ["Cross References", "CrossReferences", "CCI Reference", "References", "Ref", "Security Control"])
    txt = " ".join([cross, m_first_field(r, ["Plugin Output", "Plugin Text", "Evidence", "Output", "Finding Details", "Actual Value"]),
                    m_first_field(r, ["Synopsis", "Plugin Name", "Name", "Description", "Check Text"])])
    return m_valid_control(txt)


M_CONTROL_FIELDS = ["Control Reference", "Rule ID", "STIG ID", "CCI", "CCI ID", "Control ID", "Control Number",
                    "Vuln ID", "Requirement ID", "Check ID", "Rule_ID", "Stigid", "Vuln_ID"]


def m_host_join(rows):
    anchor("fxHostIPJoin", "Text.Combine(List.Distinct(List.RemoveItems(")
    seen = []
    for r in rows:
        v = m_safe_text(r.get("Host (IP)"))
        if v and v not in seen:
            seen.append(v)
    return "; ".join(seen)


def m_text_join(rows, col):
    anchor("fxTextJoin", "Text.Combine(List.Distinct(List.RemoveItems(")
    seen = []
    for r in rows:
        v = m_safe_text(r.get(col))
        if v and v not in seen:
            seen.append(v)
    return "; ".join(seen)


def m_compliance_baseline(norm_rows, seed_rows):
    """EMUL of qry_ComplianceBaseline: group current rows by (FindingKey, POAMRowKey), append seed,
    regroup by FindingKey (no suppression of findings that are open in the Compliance POAM)."""
    anchor("qry_ComplianceBaseline", 'Combined = Table.Combine({Table.AddColumn(SeedColumns',
           'Grouped = Table.Group(WithKey, {"_BaselineKey"}', '{"Host (IP)", each fxTextJoin(_,"Host (IP)"), type text}')
    assert "qry_CompliancePOAM" not in Q["qry_ComplianceBaseline"]
    cur = [r for r in norm_rows if r.get("ExpectedRoute") == "Compliance Baseline"]
    groups = {}
    for r in cur:
        groups.setdefault((r["FindingKey"], r["POAMRowKey"]), []).append(r)
    current = [{"FindingKey": k[0], "POAMRowKey": k[1], "Plugin ID": g[0]["Plugin ID"],
                "Control Reference": g[0]["Control Reference"], "Plugin Output": g[0]["Plugin Output"],
                "Host (IP)": m_host_join(g), "SourceRowCount": len(g)} for k, g in groups.items()]
    combined = list(seed_rows) + current
    out = {}
    for r in combined:
        out.setdefault(r.get("FindingKey") or "|".join([r.get("Plugin ID", ""), r.get("Control Reference", ""), r.get("Compliance Title", "")]), []).append(r)
    return [{"FindingKey": k, "Host (IP)": m_text_join(g, "Host (IP)"), "Plugin Output": g[0].get("Plugin Output", ""),
             "SourceRowCount": sum(int(x.get("SourceRowCount") or 0) for x in g)} for k, g in out.items()]


def py_norm(rows):
    return G.normalize_rows([dict(r) for r in rows], {}, {})


# ---------------------------------------------------------------------------------------------
# 1. CVE identity
# ---------------------------------------------------------------------------------------------
def test_multi_cve_column_same_cve_and_key_in_both_lanes():
    """Tenable SC 'CVE' is a comma list for most patch plugins. PY keeps the raw list (and its case)
    in CVE and the FindingKey; EMUL M keeps only the first CVE, upper-cased."""
    r = vuln("700001", "High")
    r["CVE"] = "cve-2021-1111, CVE-2021-2222"
    py = py_norm([r])[0]
    assert py["CVE"] == m_cve(r), (py["CVE"], m_cve(r))


def test_cve_from_text_has_no_trailing_punctuation():
    r = vuln("700002", "High")
    r["CVE"] = ""
    r["Description"] = "Fixes a flaw (CVE-2021-1234)."
    py = py_norm([r])[0]
    assert py["CVE"] == "CVE-2021-1234"
    assert m_cve(r) == "CVE-2021-1234", m_cve(r)  # EMUL: 'CVE-2021-1234).'


def test_cve_only_in_plugin_output_same_in_both_lanes():
    """EMUL M also scans Plugin Output for a CVE; PY does not. An Info row from a vulnerability scanner
    then becomes Vulnerability (POAM) in M and Informational (Source Pivot only) in PY."""
    r = vuln("700003", "Info")
    r["CVE"] = ""
    r["Plugin Output"] = "Missing patch for CVE-2020-0001"
    py = py_norm([r])[0]
    assert py["CVE"] == m_cve(r), (py["CVE"], m_cve(r))


# ---------------------------------------------------------------------------------------------
# 2. Control Reference / provenance
# ---------------------------------------------------------------------------------------------
def _sc_vuln_row(**kw):
    # Real Security Center column set: no Scanner / Scan Type columns.
    r = {"Plugin": "12345", "Plugin Name": "Microsoft SQL Server Unsupported Version", "Family": "Databases",
         "Severity": "High", "IP Address": "10.0.0.5", "DNS Name": "db1", "Plugin Text": "Installed version : 2008",
         "Synopsis": "The remote host runs Microsoft SQL Server", "Description": "Microsoft SQL Server is unsupported.",
         "CVE": "", "SourceFile": "export.csv", "SourcePath": r"C:\Data\Run01"}
    r.update(kw)
    return r


def test_word_sql_is_not_a_control_reference():
    """EMUL M accepts any token starting with 'SQL' as a control; PY needs SQL<digits>."""
    r = _sc_vuln_row()
    py = py_norm([r])[0]
    assert py["Control Reference"] == ""
    assert m_parse_control(r, m_first_field(r, M_CONTROL_FIELDS)) == "", "M finds control 'SQL' -> provenance Compliance"


def test_control_reference_choice_same_in_both_lanes():
    """PY picks by pattern priority (CCI before V-); EMUL M picks the first valid token in text order."""
    r = comp("900020", "High", "FAILED")
    for k in ("Rule ID", "STIG ID", "CCI"):
        r[k] = ""
    r["Plugin Output"] = "Checked V-123456 per CCI-000366"
    py = py_norm([r])[0]
    assert py["Control Reference"] == m_parse_control(r, ""), (py["Control Reference"], m_parse_control(r, ""))


def test_install_folder_name_does_not_change_family():
    """PY (and M, same hint list over SourcePath): a vulnerability export stored under a folder whose
    path contains STIG / SCC / SCAP / COMPLIANCE is classified Compliance."""
    r = _sc_vuln_row(SourcePath=r"C:\Users\isso\STIG_Work\Run01")
    py = py_norm([r])[0]
    assert py["SourceFamily"] == "Vulnerability", (py["SourceProvenance"], py["SourceFamily"], py["DueDate"])


# ---------------------------------------------------------------------------------------------
# 3. Headers and aliases
# ---------------------------------------------------------------------------------------------
def test_header_lookup_case_and_whitespace_same_in_both_lanes():
    """PY get_first() lower-cases and trims header names; M Record.Field is exact."""
    anchor("fxFirstField", "try Record.Field(r, _) otherwise null")
    r = vuln("700004", "High")
    r["severity "] = r.pop("Severity")
    r.pop("Risk Factor")
    py = py_norm([r])[0]
    m_sev = G.normalize_severity(m_first_field(r, ["Severity", "Risk", "Risk Factor"]))
    assert py["Severity"] == m_sev, (py["Severity"], m_sev)


@pytest.mark.parametrize("field,value", [("Date", "2026-01-01"), ("IPv4", "10.9.9.9")])
def test_alias_lists_same_in_both_lanes(field, value):
    """M has extra aliases PY lacks: 'Date' (SLA start), 'IPv4', 'Details', 'Port_Number', 'State',
    'Title' (title), 'Description'/'Finding Details' (synopsis)."""
    anchor("qry_NormalizedSource", '"Scan Date","Date"}', '"Host IP","IPv4"}')
    r = vuln("700005", "High")
    r.pop("First Observed")
    r.pop("IP Address")
    r[field] = value
    py = py_norm([r])[0]
    if field == "Date":
        m_due = G.due_date(m_first_field(r, ["First Observed", "First Seen", "First Discovered", "Published", "Scan Date", "Date"]), "High")
        assert py["DueDate"] == (m_due.isoformat() if m_due else ""), (py["DueDate"], m_due)
    else:
        assert py["IP"] == m_first_field(r, ["IP", "IP Address", "Host IP", "IPv4"])


# ---------------------------------------------------------------------------------------------
# 4. Text normalization of the POAM row key
# ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("output", ["Value:\u00a0enabled", "Line1\x0bLine2", "Page1\x0cPage2", "Stra\u00dfe gesetzt",
                                    "A\u2003B", "x" * 499 + "\U0001F600"])
def test_poam_output_key_same_in_both_lanes(output):
    """PY norm_output: regex \\s (all Unicode space), Python upper() ('ß'->'SS'), 500 code points.
    EMUL M fxNormOutput: only space/CR/LF/tab, .NET upper, 500 UTF-16 units."""
    assert G.norm_output(output) == m_norm_output(output)


def test_outputs_differing_after_500_chars_get_separate_rows():
    """Rule: POAM row = finding key + normalized per-host output. Both lanes cap the key at 500."""
    base = "Setting list: " + "A" * 600
    rows = [vuln("700006", "High", host="h1", ip="10.0.0.1", output=base + " value=1"),
            vuln("700006", "High", host="h2", ip="10.0.0.2", output=base + " value=2")]
    data = G.make_tables_lite(py_norm(rows), [])
    assert len(data["Vulnerability POAM"]) == 2


# ---------------------------------------------------------------------------------------------
# 5. Host / evidence list order
# ---------------------------------------------------------------------------------------------
def test_host_list_order_same_in_both_lanes():
    rows = py_norm([vuln("700007", "High", host="zeta", ip="10.0.0.9"),
                    vuln("700007", "High", host="alpha", ip="10.0.0.1")])
    py = G.make_tables_lite(rows, [])["Vulnerability POAM"][0]
    assert py["Host (IP)"] == m_host_join(rows), (py["Host (IP)"], m_host_join(rows))


def test_evidence_list_order_same_in_both_lanes():
    rows = py_norm([vuln("700008", "High", host="zeta", ip="10.0.0.9"),
                    vuln("700008", "High", host="alpha", ip="10.0.0.1")])
    py = G.make_tables_lite(rows, [])["Vulnerability POAM"][0]
    assert py["EvidenceVariantKeyList"] == m_text_join(rows, "EvidenceVariantKey")


# ---------------------------------------------------------------------------------------------
# 6. Compliance Baseline
# ---------------------------------------------------------------------------------------------
def _two_passing_outputs():
    return py_norm([comp("900010", "Low", "PASSED", output="Value=1", host="h1", ip="10.0.0.1"),
                    comp("900010", "Low", "PASSED", output="Value=2", host="h2", ip="10.0.0.2")])


def test_baseline_keeps_every_passing_host_python():
    """PY merge_baseline_rows keys on Plugin|Control|Title and lets the LAST row overwrite Host (IP),
    Plugin Output, POAMRowKey, SourceRowCount: host h1 disappears from the Baseline."""
    base = G.make_tables_lite(_two_passing_outputs(), [])["Compliance Baseline"]
    hosts = "; ".join(r["Host (IP)"] for r in base)
    assert "h1" in hosts and "h2" in hosts, hosts


def test_baseline_rows_same_in_both_lanes():
    norm = _two_passing_outputs()
    py = G.make_tables_lite(norm, [])["Compliance Baseline"]
    m = m_compliance_baseline(norm, [])
    assert [(r["Host (IP)"], int(r["SourceRowCount"])) for r in py] == [(r["Host (IP)"], r["SourceRowCount"]) for r in m]


def test_reopened_seed_not_in_baseline_m():
    """A seed (prior Passed) whose check now Fails must leave the Baseline. PY suppresses it
    (make_tables_lite filtered_seed); EMUL M qry_ComplianceBaseline keeps it -> MULTI-ROUTE."""
    norm = py_norm([comp("900011", "High", "FAILED", host="h1")])
    open_row = G.make_tables_lite(norm, [])["Compliance POAM"][0]
    seed = {h: open_row.get(h, "") for h in G.BASELINE_HEADERS}
    seed.update({"Status": "Closed", "Justification": "PASSED", "SourceRowCount": 1})
    py = G.make_tables_lite(norm, [seed])["Compliance Baseline"]
    assert py == []  # PY passes
    m = m_compliance_baseline(norm, [seed])
    assert m == [], m


def test_manual_closure_moves_compliance_row_to_baseline():
    norm = py_norm([comp("900012", "High", "FAILED", host="h1")])
    data = G.make_tables_lite(norm, [])
    row = data["Compliance POAM"][0]
    manual = [{"POAMRowKey": row["POAMRowKey"], "FindingKey": row["FindingKey"], "Host (IP)": row["Host (IP)"],
               "Status": "Closed", "Justification": "False Positive", "Admin Comments/Evidence": "ticket 42"}]
    G.apply_manual_state_upgrade(data["Compliance POAM"], manual)
    assert row["Status"] == "Closed"
    assert row not in data["Compliance POAM"] or row["POAMRowKey"] in {r["POAMRowKey"] for r in data["Compliance Baseline"]}, \
        "closed row stays in Compliance POAM and never reaches the Baseline"


# ---------------------------------------------------------------------------------------------
# 7. Flags and justification
# ---------------------------------------------------------------------------------------------
def test_compliance_result_conflict_is_flagged_python():
    """Rule: conflicts are flagged and kept in the POAM. M flags it; PY RowFlag stays OK."""
    anchor("qry_NormalizedSource", 'else if resultValidation="CONFLICT" then "WARNING"')
    py = py_norm([comp("900013", "Low", "FAILED")])[0]
    assert py["ExpectedRoute"] == "Compliance POAM" and py["ResultValidation"] == "CONFLICT"
    assert py["RowFlag"] == "WARNING", (py["RowFlag"], py["FlagReason"])


def test_flag_reason_same_in_both_lanes():
    """PY joins every reason with '; '; M keeps only the first (different order too)."""
    anchor("qry_NormalizedSource", 'else if sev="Unknown" then "Unknown severity requires review" else if family="Compliance" and control=""')
    r = comp("900014", "", "", cat="I")
    for k in ("Rule ID", "STIG ID", "CCI"):
        r[k] = ""
    py = py_norm([r])[0]
    assert py["FlagReason"] == "Unknown severity requires review", py["FlagReason"]


@pytest.mark.parametrize("make", [lambda: vuln("700009", "High"), lambda: comp("900015", "High", "FAILED")])
def test_justification_same_in_both_lanes(make):
    """PY normalize_justification('fp') -> 'False Positive'; M copies the raw text."""
    anchor("qry_NormalizedSource", 'else fxSafeText(rawJust)')
    r = make()
    r["Justification"] = "fp"
    py = py_norm([r])[0]
    assert py["Justification"] == m_safe_text(r["Justification"])


# ---------------------------------------------------------------------------------------------
# 8. Severity aliases, dates, CAT scope (both lanes share the defect; parity holds)
# ---------------------------------------------------------------------------------------------
def test_severity_none_is_info():
    """Nessus CSV 'Risk' = None for informational/PASSED rows. Both lanes give Unknown, so a passed
    compliance check goes to the POAM (NeedsReview) instead of the Baseline."""
    assert G.normalize_severity("None") == "Info"
    r = comp("900016", "None", "")
    assert py_norm([r])[0]["ExpectedRoute"] == "Compliance Baseline"


@pytest.mark.parametrize("raw,expected", [("0", "Info"), ("1", "Low"), ("2", "Medium"), ("3", "High"), ("4", "Critical")])
def test_severity_numeric_tenable_scale(raw, expected):
    """Tenable SC severity ids are 0-4. Both lanes map 1..5 (4 -> High, 0 -> Unknown)."""
    anchor("fxNormalizeSeverity", 's="4" then "High"')
    assert G.normalize_severity(raw) == expected


@pytest.mark.parametrize("raw", ["Jan 1, 2026 08:00:00 EST", "01/01/2026 08:00:00", "1/1/2026 8:00 AM"])
def test_first_discovered_formats_give_due_date(raw):
    """Security Center writes 'Mon D, YYYY HH:MM:SS TZ'. PY parse_date() only tries s[:11] with
    fixed formats, so these get no DueDate (SLA 'No Due Date')."""
    assert G.due_date(raw, "High") == dt.date(2026, 1, 22)


def test_m_date_parse_is_culture_explicit():
    """M fxParseDate = Date.From/Date.FromText with the machine culture: '01/05/2026' is 5 Jan on
    en-US and 1 May on en-GB; PY is fixed m/d/Y. Needs an explicit format or culture."""
    assert "en-US" in Q["fxParseDate"] or "Format=" in Q["fxParseDate"], Q["fxParseDate"]


def test_cat_never_from_description_or_titles():
    """Rule: CAT sources are STIG Severity, CAT, CAT Level, Cross References CAT|x (and output).
    Tier 3 in both lanes also reads Description, Synopsis, Plugin Name, Check Text, Rule Title."""
    anchor("fxExtractCAT", '"Description","Check Text"')
    assert G.extract_cat({"Description": "Applies to CAT II systems"})[0] == "Unknown"


# ---------------------------------------------------------------------------------------------
# 9. POAM IDs, repository carry, Scanner Result
# ---------------------------------------------------------------------------------------------
def test_compliance_poam_ids_follow_severity_order():
    """PY orders only VUL IDs; COMP/APP IDs follow source order. M CompliancePOAM numbers rows after a
    Table.NestedJoin (manual overlay), whose output order is not guaranteed."""
    rows = py_norm([comp("900030", "Medium", "REVIEW"), comp("900031", "Critical", "FAILED")])
    first = G.make_tables_lite(rows, [])["Compliance POAM"][0]
    assert first["Severity"] == "Critical", first["Severity"]
    assert "Table.Sort" in Q["qry_CompliancePOAM"]


def test_vulnerability_repository_not_carried_only_in_m():
    """M qry_VulnerabilityPOAM carries AssignedTo/Milestones/TargetCompletion/Admin Comments from
    tblVulnerabilityRepository by FindingKey (all output rows); PY has no such step."""
    assert "qry_VulnerabilityRepository" not in Q["qry_VulnerabilityPOAM"]


def m_scanner_result(output):
    anchor("fxScannerResult", "Lines.FromText(fxSafeText(output))", 'Text.SplitAny(Text.Trim(Text.Range(_,7)), " #(tab)")')
    vals = set()
    t = m_safe_text(output).replace("\r\n", "\n").replace("\r", "\n")
    for line in t.split("\n"):
        u = m_upper(m_trim(line))
        if u.startswith("RESULT:"):
            parts = [p for p in _split_any(m_trim(u[7:]), " \t") if p]
            if parts and parts[0] in {"PASSED", "WARNING", "FAILED", "ERROR"}:
                vals.add(parts[0])
    return "; ".join(sorted(vals))


@pytest.mark.parametrize("text", ["Check 1\x0cResult: FAILED", "Check 1\u2028Result: FAILED", "Result: FAILED\u00a0(policy)"])
def test_scanner_result_same_in_both_lanes(text):
    assert G.parse_scanner_result(text) == m_scanner_result(text)
