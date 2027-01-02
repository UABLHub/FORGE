"""A27J contextual CVEs never become scanner CVEs. M assertions/emulation are not native Excel evidence."""
import pytest
from test_a26b_routing_parity import G, Q, py_norm, m_cve_provenance
from test_rules import comp, vuln

def triple(row):
    return row["CVE"], row["Referenced CVEs"], row["CVE Source"]


@pytest.mark.parametrize("field", ["Synopsis", "Description", "Name", "Title", "Cross References", "Finding ID", "Vulnerability Id"])
@pytest.mark.parametrize("severity,route,ftype", [("Medium", "Needs Classification", "Unknown"), ("High", "Vulnerability POAM", "Unclassified")])
def test_context_only_never_suppresses_the_no_id_d3_rule(field, severity, route, ftype):
    row = {"Severity": severity, "CVE": "", "Synopsis": "Context only", field: "check mentions CVE-2024-1000"}
    norm = py_norm([row])[0]
    assert triple(norm) == m_cve_provenance(row) == ("", "CVE-2024-1000", "Referenced in text")
    assert norm["Plugin ID"] == ""
    assert norm["ExpectedRoute"] == route and norm["FindingType"] == ftype
    # No contextual identifier in the FindingKey identity slot (title could mention it).
    assert norm["FindingKey"].split("|")[2] == ""
    assert 'noId = not inspector and plugin0 = "" and cve = ""' in Q["qry_NormalizedSource"]


def test_scanner_cve_wins_without_new_text_scan():
    row = {"Severity": "Medium", "CVE": "CVE-2024-1001; cve-2024-1000", "Synopsis": "CVE-2024-1002 context"}
    norm = py_norm([row])[0]
    assert triple(norm) == m_cve_provenance(row) == ("CVE-2024-1000; CVE-2024-1001", "", "Scanner")
    assert norm["ExpectedRoute"] == "Vulnerability POAM" and norm["FindingType"] == "Vulnerability"


@pytest.mark.parametrize("raw", [{"Scanner": "AWS Inspector"}, {"Tool": "Amazon-Inspector"}, {"Resource Type": "AWS_EC2_INSTANCE"}, {"Resource Type": "AWS_ECR_CONTAINER_IMAGE"}, {"Resource Type": "AWS_LAMBDA_FUNCTION"}])
def test_inspector_real_identifier_counts_as_scanner(raw):
    row = {"Severity": "High", "Vulnerability Id": "CVE-2023-5000", **raw}
    assert triple(py_norm([row])[0]) == m_cve_provenance(row) == ("CVE-2023-5000", "", "Scanner")


def test_info_context_matches_steven_example():
    row = vuln("161691", "Info")
    row.update({"CVE": "", "Synopsis": "Mitigation check references CVE-2022-30190"})
    norm = py_norm([row])[0]
    assert triple(norm) == m_cve_provenance(row) == ("", "CVE-2022-30190", "Referenced in text")
    assert norm["ExpectedRoute"] == "Source Pivot Only"
    assert not G.make_tables_lite([norm], [])["Vulnerability POAM"]


def test_multi_host_reference_union_keeps_every_reference():
    rows = [dict(vuln("700001", "High", host="h1"), CVE="", Description="CVE-2022-1111"),
            dict(vuln("700001", "High", host="h2"), CVE="", Description="CVE-2022-2222")]
    table = G.make_tables_lite(py_norm(rows), [])["Vulnerability POAM"]
    assert len(table) == 1
    assert triple(table[0]) == ("", "CVE-2022-1111; CVE-2022-2222", "Referenced in text")
    assert "CVE-2022" not in table[0]["FindingKey"]


def test_baseline_context_union_across_evidence_variants_and_seed():
    rows = [dict(comp("900001", "Low", "PASSED", output="A"), Description="CVE-2022-1111"),
            dict(comp("900001", "Low", "PASSED", output="B"), Description="CVE-2022-2222")]
    base = G.make_tables_lite(py_norm(rows), [])["Compliance Baseline"]
    assert len(base) == 1
    assert base[0]["Referenced CVEs"] == "CVE-2022-1111; CVE-2022-2222"
    assert base[0]["CVE Source"] == "Referenced in text"
    seed = [dict(base[0], **{"Referenced CVEs": "CVE-2022-3333"})]
    merged = G.make_tables_lite(py_norm(rows), seed)["Compliance Baseline"]
    assert merged[0]["Referenced CVEs"] == "CVE-2022-1111; CVE-2022-2222; CVE-2022-3333"


def test_all_analyst_outputs_have_provenance_fields_in_both_lanes():
    for hdrs, q in ((G.VULN_HEADERS, "qry_VulnerabilityPOAM"), (G.COMP_HEADERS, "qry_CompliancePOAM"),
                    (G.APP_HEADERS, "qry_ApplicationPOAM"), (G.BASELINE_HEADERS, "qry_ComplianceBaseline"),
                    (G.NEEDS_CLASS_HEADERS, "qry_NeedsClassification")):
        assert "Referenced CVEs" in hdrs and "CVE Source" in hdrs
        assert '"Referenced CVEs","CVE Source"' in Q[q].rsplit("Output = ", 1)[-1]
        if q != "qry_NeedsClassification":
            assert '{"Referenced CVEs", each fxSplitJoin(_,"Referenced CVEs"), type text}' in Q[q]
            assert 'List.Contains(ss,"Scanner") then "Scanner"' in Q[q]
    assert "Referenced CVEs" in G.SOURCE_HEADERS and "CVE Source" in G.SOURCE_HEADERS
    assert Q["qry_ComplianceBaseline"].count('{"Referenced CVEs", each fxSplitJoin(_,"Referenced CVEs"), type text}') == 2


def test_long_contextual_list_is_capped_at_entry_boundary_and_marked():
    row = {"Severity": "Medium", "Description": " ".join(f"CVE-2026-{x:05d}" for x in range(2500))}
    norm = py_norm([row])[0]
    assert triple(norm) == m_cve_provenance(row)
    assert len(norm["Referenced CVEs"]) <= G.XL_CELL_LIMIT
    assert norm["Referenced CVEs"].endswith(" more)") and norm["CVE"] == ""
