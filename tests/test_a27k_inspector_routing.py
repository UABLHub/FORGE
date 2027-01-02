"""Named Inspector adapter and fail-closed coverage; M structure is not native Excel execution."""
import pytest

from test_a26b_routing_parity import G, Q, py_norm

CVE1 = "CVE-2024-1000"
CVE2 = "CVE-2024-2000"
IP1 = "192.0.2.1"
IP2 = "192.0.2.2"


def inspector(cve=CVE1, ip=IP1, resource_type="AWS_EC2_INSTANCE", **kw):
    return {
        "SourceFile": "inspector.csv",
        "Vulnerability Id": cve,
        "Resource Type": resource_type,
        "Title": "Exposed package",
        "Vendor Severity": "HIGH",
        "Resource ID": "i-fixture",
        "Resource Private Ipv4": ip,
        "Affected Packages": "openssl",
        "Package Names": "openssl-libs",
        "Package Installed Version": "1.0",
        "Fixed in Version": "1.1",
        "Fix Available": "YES",
        "Package Remediation": "Install security update",
        "Container Image Tags": "tag-fixture",
        "Description": "Package description references CVE-2024-9000",
        "First Observed At": "2026-01-01",
        "Status": "ACTIVE",
        **kw,
    }


def acas(cve=CVE1, ip=IP1, **kw):
    return {
        "SourceFile": "tenable.csv",
        "Scanner": "Tenable.sc",
        "Plugin ID": "123456",
        "Plugin Name": "Package vulnerability",
        "Risk Factor": "High",
        "Severity": "High",
        "IP Address": ip,
        "CVE": cve,
        "Plugin Output": "Finding evidence",
        "Status": "Open",
        **kw,
    }


def test_real_headers_map_title_ip_evidence_remediation_and_cve():
    row = py_norm([inspector()])[0]
    assert row["SourceProvenance"] == "AWS Inspector"
    assert row["CVE"] == CVE1 and row["CVE Source"] == "Scanner"
    assert row["Synopsis"] == "Exposed package"
    assert row["Host (IP)"] == f"i-fixture ({IP1})"
    assert row["Severity"] == "High"
    assert row["RemediationSteps"] == "Install security update"
    assert row["First Observed"] == "2026-01-01"
    for label, val in [
        ("Affected Packages", "openssl"), ("Package Names", "openssl-libs"),
        ("Package Installed Version", "1.0"), ("Fixed in Version", "1.1"),
        ("Fix Available", "YES"), ("Container Image Tags", "tag-fixture"),
    ]:
        assert f"{label}: {val}" in row["Plugin Output"]


@pytest.mark.parametrize("resource_type", ["AWS_ECR_CONTAINER_IMAGE", "AWS_LAMBDA_FUNCTION"])
def test_native_resource_classification_is_app(resource_type):
    raw = inspector(resource_type=resource_type)
    row = py_norm([raw, acas()])[0]
    assert row["ExpectedRoute"] == "Application POAM"
    assert row["Vulnerability Id"] == CVE1


def test_subset_ecr_and_unknown_type_not_inferred_ec2():
    subset = {"Title": "OpenSSL", "Vendor Severity": "HIGH", "Description": "Affected package",
              "Package Installed Version": "1.0", "Fix Available": "YES", "Fixed in Version": "1.1",
              "Container Image Tags": "tag-fixture", "Resource ID": "image-fixture"}
    row = py_norm([subset])[0]
    assert row["SourceProvenance"] == "AWS Inspector"
    assert row["ExpectedRoute"] == "Application POAM"
    subset.pop("Container Image Tags")
    row = py_norm([subset])[0]
    assert row["ExpectedRoute"] == "Needs Classification"
    assert "resource type requires classification" in row["Flags"]


def test_explicit_unsupported_type_is_not_overridden_by_image_tags():
    row = py_norm([inspector(resource_type="AWS_S3_BUCKET")])[0]
    assert row["ExpectedRoute"] == "Needs Classification"


@pytest.mark.parametrize("sev,normal", [("CRITICAL", "Critical"), ("HIGH", "High"),
    ("MEDIUM", "Medium"), ("LOW", "Low"), ("INFORMATIONAL", "Info"),
    ("UNTRIAGED", "Unknown")])
def test_inspector_vendor_severity(sev, normal):
    row = py_norm([inspector(**{"Vendor Severity": sev})])[0]
    assert row["Severity"] == normal
    if normal == "Unknown":
        assert "unknown severity requires review" in row["Flags"]
    if normal == "Info":
        assert row["ExpectedRoute"] == "Source Pivot Only"


def test_duplicate_lists_and_complete_coverage_required():
    # Three of four CVE/IP pairs are covered; do not suppress until the fourth arrives.
    raw = inspector(f"{CVE1}; {CVE2}", f'["{IP2}", "{IP1}", "{IP1}"]')
    prior = [acas(CVE1, IP1), acas(CVE1, IP2), acas(CVE2, IP1)]
    partial = py_norm([raw] + prior)[0]
    assert partial["ExpectedRoute"] == "Vulnerability POAM"
    assert partial["IP"] == f"{IP1}, {IP2}"
    full = py_norm([raw] + prior + [acas(CVE2, IP2)])[0]
    assert (full["ExpectedRoute"], full["RouteStatus"], full["RouteReason"]) == (
        "Source Pivot Only", "Covered by ACAS", "Covered by ACAS")


@pytest.mark.parametrize("extra", [
    {"CVE": "", "Description": f"Only mentions {CVE1}"},
    {"Severity": "Info"},
    {"Status": "Closed"},
    {"Scanner": "CustomScanner", "SourceFile": "acas.csv"},
    {"Scanner": "CustomScanner", "ACAS Plugin ID": "999999", "SourceFile": "acas.csv"},
    {"Scanner": "Tenable", "Tool": "Qualys"},
    {"Scanner": "", "IP Address": "invalid"},
])
def test_no_false_acas_coverage(extra):
    row = py_norm([inspector(), acas(**extra)])[0]
    assert row["ExpectedRoute"] == "Vulnerability POAM"


@pytest.mark.parametrize("ip", ["", "192.0.2.1, invalid", "192.000.2.1", '["192.0.2.1",null]', "192.0.2.256"])
def test_missing_or_malformed_private_ip_is_not_covered(ip):
    row = py_norm([inspector(ip=ip), acas()])[0]
    assert row["ExpectedRoute"] == "Vulnerability POAM"


def test_ip_separators_clean_and_invalid():
    for ip in (f"{IP1} {IP2}", f"{IP1};{IP2}", f"{IP2},{IP1}", f'["{IP2}","{IP1}"]'):
        assert G._a27k_ipv4s(ip) == [IP1, IP2]
    for ip in ("", f"{IP1}, invalid", '["192.0.2.1",7]', "1.2.3.-4"):
        assert G._a27k_ipv4s(ip) == []


def test_metadata_only_diagnostic_inspector_not_a_finding():
    row = py_norm([{"SourceFile": "AWS Inspector.csv", "SourcePath": "fixtures/",
                    "SourceRow": "2", "ImportStatus": "Imported_NOROWS"}])[0]
    assert row["ExpectedRoute"] == "Source Pivot Only"
    assert row["RouteStatus"] == "Informational Only"
    assert row["RouteReason"] == G.A27B_REASON_BLANK


def test_acas_identifier_and_schema_contract():
    assert G._a27k_is_acas({"ACAS Plugin ID": "5"})
    assert G._a27k_is_acas({"Plugin ID": "5", "Plugin Text": "evidence"})
    assert G._a27k_is_acas({"Plugin ID": "5", "Plugin Output": "evidence",
                           "Risk Factor": "Medium", "Plugin Name": "check"})
    assert not G._a27k_is_acas({"Plugin ID": "5", "Plugin Output": "evidence", "Risk Factor": "Medium"})
    assert not G._a27k_is_acas({"Plugin ID": "5", "Plugin Text": "evidence", "Tool": "CustomScanner",
                               "SourceFile": "acas.csv"})
    assert not G._a27k_is_acas({"Product": "Nessus"})


def test_m_contract_all_pair_anti_join_and_no_new_wide_buffer():
    n = Q["qry_NormalizedSource"]
    assert "inspector = if blank then false else fxA27KIsInspector(r)," in n
    assert "inspectorId <> \"\" and inspector then fxCVEList(inspectorId)" in n
    assert 'if inspector then fxFirstField(r,{"Resource Private Ipv4","IP","IP Address","Host IP","IPv4"})' in n
    assert 'and [Status]<>"Closed" and [#"CVE Source"]="Scanner"' in n
    assert 'else if [Status]="Suppressed" then "Covered by ACAS; suppressed in AWS Inspector" else "Covered by ACAS"' in n
    assert 'Table.NestedJoin(PairRows,{"_Pair"},AcasPairs,{"_Pair"},"_Miss",JoinKind.LeftAnti)' in n
    assert 'Table.NestedJoin(AllIds,{"_A27KRow"},Missing,{"_A27KRow"},"_Uncovered",JoinKind.LeftAnti)' in n
    for line in n.splitlines():
        if "Table.Buffer(" in line:
            assert ("Table.Buffer(Normalized)" in line or "Hdr" in line
                    or '{"_A27KRow","_Pair"}' in line or '{"_Pair"}' in line or "Covered0" in line)
    assert "Conflict or Other then false" in Q["fxA27KIsACAS"]
    assert "List.IsEmpty(tokens)" in Q["fxA27KIPv4s"]


def test_cartesian_pair_cap_fails_closed():
    cves = "; ".join(f"CVE-2024-{i:04d}" for i in range(101))
    ips = ", ".join(f"192.0.2.{i}" for i in range(1, 101))
    assert len(G._a27k_pairs({"CVE": cves, "CVE Source": "Scanner", "IP": IP1})) == 101
    assert not G._a27k_pairs({"CVE": cves, "CVE Source": "Scanner", "IP": ips})
    assert 'List.Count(cves) * List.Count(ips) > 10000 then {}' in Q["fxA27KPairs"]
