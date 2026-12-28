"""A25 regression fixtures for schema coalescing, routing and evidence identity.

The executable data assertions use the Python reference lane on synthetic data.
Generated-M assertions check architecture only; native Excel is required to prove
runtime Power Query parity for these fixtures.
"""
import base64
import re


from test_rules import _load_generator, write_csv, comp


def _decode_evidence(key):
    assert key.startswith("EV1.")
    parts = key.split(".")[1:]
    assert len(parts) == 6
    return tuple(base64.b64decode(part).decode("utf-8") for part in parts)


def test_mixed_file_schemas_coalesce_per_row_not_per_global_header(tmp_path):
    """An alias present in a combined table must not mask a row's populated fallback."""
    g = _load_generator()
    # First file deliberately has both aliases, reversed physical column order,
    # and a non-blank alternative which must lose to an earlier populated alias.
    file1 = [
        {"Source Family": "Vulnerability", "Plugin": "700999", "Plugin ID": "700002.0",
         "Risk": "Critical", "Severity": "Low", "Plugin Text": "losing evidence",
         "Plugin Output": "winner", "Plugin Name": "Patch check", "Hostname": "wrong1",
         "Host": "alpha", "IP Address": "10.0.0.1", "First Seen": "2026-01-02",
         "Solution": "Patch approved"},
        {"Source Family": "Vulnerability", "Plugin": "700001", "Plugin ID": " \t ",
         "Risk": "High", "Severity": "  ", "Plugin Text": "fallback proof",
         "Plugin Output": "\t", "Plugin Name": "Patch check", "Hostname": "beta",
         "Host": " ", "IP Address": "10.0.0.2", "First Seen": "2026-01-02",
         "Solution": "Patch approved"},
    ]
    write_csv(tmp_path / "01.csv", list(file1[0]), file1)
    # Second file has neither canonical Plugin ID nor Plugin Output, and a
    # header outside the known explicit remediation aliases.
    file2 = [
        {"Source Family": "Vulnerability", "Plugin_ID": "700003_V2",
         "Risk Factor": "Critical", "Plugin Name": "Patch check",
         "Plugin Text": "multiline\nproof", "DNS Name": "gamma",
         "Host IP": "10.0.0.3", "First Discovered": "2026-01-03",
         "Remediation Guidance (owner's choice)": "Apply the approved upgrade."}
    ]
    write_csv(tmp_path / "02.csv", list(file2[0]), file2)
    raw, _ = g.load_source_rows(tmp_path)
    rows = g.normalize_rows(raw, {}, {})
    assert [(r["Plugin ID"], r["Severity"], r["Plugin Output"], r["Host (IP)"]) for r in rows] == [
        ("700002", "Low", "winner", "alpha (10.0.0.1)"),
        ("700001", "High", "fallback proof", "beta (10.0.0.2)"),
        ("700003", "Critical", "multiline\nproof", "gamma (10.0.0.3)"),
    ]
    assert [r["First Observed"] for r in rows] == ["2026-01-02", "2026-01-02", "2026-01-03"]
    assert [r["ExpectedRoute"] for r in rows] == ["Vulnerability POAM"] * 3
    assert rows[2]["RemediationSteps"] == "Apply the approved upgrade."
    assert [(r["SourceFile"], r["SourceRow"]) for r in rows] == [
        ("01.csv", 2), ("01.csv", 3), ("02.csv", 2),
    ]
    data = g.make_tables_lite(rows, [])
    assert [(r["POAM ID"], r["Plugin ID"]) for r in data["Vulnerability POAM"]] == [
        ("VUL00001", "700003"), ("VUL00002", "700001"), ("VUL00003", "700002"),
    ]
    assert all(r["RouteResult"] == "PASS" for r in data["Route Reconciliation"])


def test_case_and_outer_space_in_headers_python_reference_contract():
    """Python's ordinary alias helper is case/outer-space insensitive.

    CAT extraction is a separate exact-header search. The generated M A24 alias
    helper was exact-name-only; native parity of case-only variants is NOT
    established merely because this Python fixture passes.
    """
    g = _load_generator()
    row = {"Source Family": "Vulnerability", " plugin_id ": "800001",
           " SEVERITY ": "High", " Plugin Text ": "evidence",
           " HOSTNAME ": "node", "IP Address": "10.0.0.9",
           "Plugin Name": "OS check", "Solution": "Patch",
           "cat": "I", "STIG Severity": "III"}
    r = g.normalize_rows([row], {}, {})[0]
    assert (r["Plugin ID"], r["Severity"], r["Plugin Output"], r["Host (IP)"]) == (
        "800001", "High", "evidence", "node (10.0.0.9)",
    )
    assert (r["CAT"], r["CAT Source Field"], r["CAT Source Value"]) == (
        "CAT III", "STIG Severity", "III",
    )
    assert r["ExpectedRoute"] == "Vulnerability POAM"


def test_long_plugin_text_keeps_full_output_and_evidence_after_grouping(tmp_path):
    """POAMRowKey keeps its existing 500-char grouping cap, not evidentiary truncation."""
    g = _load_generator()
    prefix = "a" * 580 + "\r\n \t café "
    one = prefix + "tail-one\r\nResult: WARNING"
    two = prefix + "tail-two\r\nResult: FAILED"
    third = "b" + prefix[1:] + "tail-three\r\nResult: FAILED"
    # Distinct variants beyond character 500 deliberately group, but both full
    # evidence keys must survive and Result: parsing must still see the tail.
    raws = [
        comp("900001", "High", "FAILED", output=one, host="a", ip="10.0.0.1"),
        comp("900001", "High", "FAILED", output=two, host="b", ip="10.0.0.2"),
        comp("900001", "High", "FAILED", output=third, host="c", ip="10.0.0.3"),
    ]
    for r in raws:
        r["Plugin Text"] = r.pop("Plugin Output")
    write_csv(tmp_path / "01.csv", list(raws[0]), raws)
    raw, _ = g.load_source_rows(tmp_path)
    rows = g.normalize_rows(raw, {}, {})
    assert [r["Plugin Output"] for r in rows] == [one, two, third]
    assert [r["Scanner Result"] for r in rows] == ["WARNING", "FAILED", "FAILED"]
    assert [r["Scanner Result Validation"] for r in rows] == ["CONFLICT", "PASS", "PASS"]
    assert all(r["ExpectedRoute"] == "Compliance POAM" for r in rows)
    assert rows[0]["POAMRowKey"] == rows[1]["POAMRowKey"] != rows[2]["POAMRowKey"]
    assert rows[0]["POAMRowKey"].rsplit("|POAM|", 1)[1] == "A" * 500
    assert rows[0]["EvidenceVariantKey"] != rows[1]["EvidenceVariantKey"]
    for r, suffix, host in zip(rows, ("TAIL-ONE RESULT: WARNING", "TAIL-TWO RESULT: FAILED", "TAIL-THREE RESULT: FAILED"), ("a", "b", "c")):
        parts = _decode_evidence(r["EvidenceVariantKey"])
        assert parts[:4] == ("Compliance", "900001", "", "AC-01")
        assert parts[4].startswith(host + " (")
        assert "CAFé " in parts[5] and parts[5].endswith(suffix) and len(parts[5]) > 500
    output = g.make_tables_lite(rows, [])["Compliance POAM"]
    assert len(output) == 2
    group0 = next(r for r in output if r["SourceRowCount"] == 2)
    assert group0["Plugin Output"] == one  # first raw occurrence, full original text
    assert set(group0["EvidenceVariantKeyList"].split("; ")) == {rows[0]["EvidenceVariantKey"], rows[1]["EvidenceVariantKey"]}
    assert group0["Scanner Result"] == "FAILED; WARNING"
    assert group0["Scanner Result Validation"] == "CONFLICT"
    assert group0["Host (IP)"] == "a (10.0.0.1); b (10.0.0.2)"


def test_routing_uses_structured_result_and_separate_evidence_alias_precedence():
    """Late enrichment must not change structured-result routing or CAT precedence."""
    g = _load_generator()
    source = [
        dict(comp("900011", "Low", "FAILED", host="low-fail"), **{
            "Status": " ", "Plugin Output": "display evidence\nResult: FAILED",
            "Plugin Text": "scanner evidence\nResult: PASSED",
            "CAT": "not a CAT", "STIG Severity": "II",
            "CAT Level": "III", "Cross References": "CAT|I,CCI|CCI-1234"}),
        dict(comp("900012", "Info", "PASSED", host="info-pass"), **{
            "Status": "", "Plugin Text": "Result: FAILED",
            "CAT": "Unknown", "CAT Level": "", "Cross References": "CAT|III"}),
        dict(comp("900013", "Medium", "MANUAL", host="medium-manual"), **{
            "Status": "", "Plugin Text": "Result: WARNING",
            "CAT Level": "", "Cross References": "", "CAT": "Unknown"}),
    ]
    rows = g.normalize_rows(source, {}, {})
    assert [(r["ExpectedRoute"], r["Status"]) for r in rows] == [
        ("Compliance POAM", "Open (New)"), ("Compliance Baseline", "Closed"),
        ("Compliance POAM", "Open (New)"),
    ]
    assert [r["ResultValidation"] for r in rows] == ["CONFLICT", "PASS", "PASS"]
    assert [r["Scanner Result Validation"] for r in rows] == ["PASS", "CONFLICT", "PASS"]
    assert rows[0]["Plugin Output"] == "display evidence\nResult: FAILED"
    assert rows[0]["Scanner Result"] == "PASSED"
    assert [(r["CAT"], r["CAT Source Field"]) for r in rows] == [
        ("CAT II", "STIG Severity"), ("CAT III", "Cross References"), ("Unknown", ""),
    ]
    assert rows[2]["DueDate"] == ""
    output = g.make_tables_lite(rows, [])
    assert [r["Plugin ID"] for r in output["Compliance POAM"]] == ["900011", "900013"]
    assert [r["Plugin ID"] for r in output["Compliance Baseline"]] == ["900012"]


def test_route_filter_preserves_application_and_review_queues():
    """Keep lower-volume routes, including unknown actionable findings, in scope."""
    g = _load_generator()
    rows = g.normalize_rows([
        {"Source Family": "Application", "Vulnerability Id": "ISSUE-1",
         "Severity": "High", "Package": "package", "Fixed in": "2.0",
         "Plugin Name": "Dependency", "Plugin Output": "Installed version: 1"},
        {"Severity": "Medium", "Plugin Name": "unclassified check", "Description": "No route proof"},
        {"Severity": "Info", "Plugin Name": "inventory only", "Plugin Output": "inventory"},
    ], {}, {})
    assert [(r["ExpectedRoute"], r["RouteStatus"]) for r in rows] == [
        ("Application POAM", "Routed"),
        ("Needs Classification", "Needs Classification"),
        ("Source Pivot Only", "Informational Only"),
    ]
    data = g.make_tables_lite(rows, [])
    assert len(data["Application POAM"]) == 1
    assert len(data["Needs Classification"]) == 1
    assert not data["Vulnerability POAM"] and not data["Compliance POAM"]
    assert not data["Compliance Baseline"]


def test_m_normalization_has_route_filter_before_evidence_enrichment(tmp_path):
    """Check the generated A25 graph, not an earlier dead Python string."""
    g = _load_generator()
    q = g.build_pq_queries(tmp_path)
    helper_name = "fxA25NormalizeRows"
    assert helper_name in q
    body = q[helper_name]
    # Alias resolution uses the schema, while the row processing constructs
    # typed columns; the old record/table conversions and alias-per-row helper
    # are forbidden in the hot normalization function.
    assert "Table.ColumnNames" in body
    assert "Table.AddColumn" in body
    assert "Table.ToRecords" not in body and "Table.FromRecords" not in body
    assert "fxFirstField(" not in body and "fxRecordFieldOrDefault(" not in body
    route_filter = re.search(r"\bKept\s*=\s*(?:if wantedRoute = null then Classified else )?Table\.SelectRows\s*\(", body)
    assert route_filter is not None
    for compute in ("fxNormOutput", "fxMakeEvidenceVariantKey"):
        call = re.search(r"\b" + compute + r"\s*\(", body)
        assert call is not None and call.start() > route_filter.start()
    assert "Src = qry_RawSource" in q["qry_NormalizedSource"]
    assert re.search(r"\bfxA25NormalizeRows\s*\(\s*Src\s*,\s*null\s*,\s*false\s*\)", q["qry_NormalizedSource"])
    # All five live consuming queries must bypass the all-route diagnostic.
    consumers = {
        "qry_VulnerabilityPOAM": ("Vulnerability POAM", "true"),
        "qry_CompliancePOAM": ("Compliance POAM", "true"),
        "qry_ApplicationPOAM": ("Application POAM", "true"),
        "qry_ComplianceBaseline": ("Compliance Baseline", "false"),
        "qry_NeedsClassification": ("Needs Classification", "false"),
    }
    for query, (route, open_only) in consumers.items():
        pattern = r"\bfxA25NormalizeRows\s*\(\s*qry_RawSource\s*,\s*\"" + re.escape(route) + r"\"\s*,\s*" + open_only + r"\s*\)"
        assert re.search(pattern, q[query]), query
        assert "qry_NormalizedSource" not in q[query], query


def test_seeded_baseline_survives_other_routes_python_reference():
    """Route-first must not discard the baseline seed; reopening suppression is
    the existing Python contract (A24 M suppression gap remains a separate issue).
    """
    g = _load_generator()
    prior_rows = g.normalize_rows([
        comp("900021", "Low", "PASSED", output="old evidence"),
        comp("900022", "Low", "PASSED", output="old retained"),
    ], {}, {})
    seed = g.make_tables_lite(prior_rows, [])["Compliance Baseline"]
    current = g.normalize_rows([
        comp("900021", "High", "FAILED", output="new evidence"),
        comp("900023", "Low", "PASSED", output="new passed"),
    ], {}, {})
    tables = g.make_tables_lite(current, seed)
    assert [r["Plugin ID"] for r in tables["Compliance POAM"]] == ["900021"]
    assert {r["Plugin ID"] for r in tables["Compliance Baseline"]} == {"900022", "900023"}
    assert all(r["Status"] == "Closed" for r in tables["Compliance Baseline"])
