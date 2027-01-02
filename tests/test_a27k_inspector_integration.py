"""Synthetic real-header CSV end-to-end A27K acceptance, not native M execution."""
from pathlib import Path
from collections import Counter
import datetime as dt

from test_rules import _load_generator

G = _load_generator()
FIXTURE = Path(__file__).resolve().parents[1] / "testdata/FORGE_A27K_INSPECTOR/inputs"


def fixture():
    raw, manifest = G.load_source_rows(FIXTURE)
    assert len(raw) == 27
    norm = G.normalize_rows(raw, {}, {})
    data, manual = G.build_lifecycle_tables(norm, [], [], run_date=dt.date(2027, 1, 1))
    return raw, norm, data, manual, manifest


def inspector_rows(raw, norm):
    return {r["Title"]: n for r, n in zip(raw, norm) if r.get("Title")}


def test_real_csv_inspector_routing_and_coverage():
    raw, norm, data, _, _ = fixture()
    by_title = inspector_rows(raw, norm)
    assert by_title["full-coverage"]["ExpectedRoute"] == "Source Pivot Only"
    assert by_title["full-coverage"]["RouteReason"] == "Covered by ACAS; suppressed in AWS Inspector"
    assert by_title["full-coverage"]["Status"] == "Suppressed"
    for title in ("partial-cve", "partial-ip", "context-only-acas", "closed-acas", "info-acas",
                  "wrong-host", "missing-ip", "malformed-ip", "suppressed-ec2", "untriaged-ec2"):
        assert by_title[title]["ExpectedRoute"] == "Vulnerability POAM", (title, by_title[title])
    for title in ("ecr-app", "lambda-app", "suppressed-app"):
        assert by_title[title]["ExpectedRoute"] == "Application POAM", (title, by_title[title])
    for title in ("closed-app", "closed-ec2"):
        assert by_title[title]["Status"] == "Closed"
        assert not any(r.get("Synopsis") == title for sheet in ("Vulnerability POAM", "Application POAM") for r in data[sheet])
    for title, n in by_title.items():
        assert n["CVE Source"] == "Scanner", title
        assert n["SourceProvenance"] == "AWS Inspector", title
    assert by_title["untriaged-ec2"]["Severity"] == "Unknown"
    assert "severity" in (" ".join(str(by_title["untriaged-ec2"].get(k, "")) for k in ("Flags", "FlagReason"))).lower()
    assert tuple(map(lambda name: len(data[name]), ("Vulnerability POAM", "Compliance POAM", "Compliance Baseline",
                                                   "Application POAM", "Needs Classification"))) == (14, 1, 1, 3, 1)
    # A covered row is not a routed orphan, and IDs of active POAM entries are unique.
    assert not any(r.get("Synopsis") == "full-coverage" for r in data["Route Reconciliation"])
    for name in ("Vulnerability POAM", "Application POAM", "Compliance POAM"):
        ids = [r["POAM ID"] for r in data[name]]
        assert len(ids) == len(set(ids))


def test_suppressed_status_and_source_fields_in_actual_groups():
    raw, norm, data, _, _ = fixture()
    vuln = data["Vulnerability POAM"]
    app = data["Application POAM"]
    suppressed = [r for r in vuln + app if r.get("Status") == "Suppressed"]
    assert len(suppressed) == 2, [(r.get("Synopsis"), r.get("Status")) for r in vuln+app]
    for r in suppressed:
        assert "Suppressed in AWS Inspector" in r.get("Flags", "")
        assert r.get("DueDate"), r
        assert r.get("SLAStatus") != "Closed"
        assert r.get("Finding Source") == "AWS Inspector"
        assert r.get("Source File") == "03-inspector.csv"
    row = next(r for r in vuln if r.get("Plugin ID") == "710001")
    assert row["Finding Source"] == "ACAS / Tenable"
    assert row["Source File"] == "01-acas.csv; 02-acas.csv"
    assert row["SourceRowCount"] == 3
    assert data["Needs Classification"][0]["Finding Source"] == "Unknown"
    assert data["Needs Classification"][0]["Source File"] == "05-unknown.csv"
    for headers in (G.VULN_HEADERS, G.COMP_HEADERS, G.APP_HEADERS, G.NEEDS_CLASS_HEADERS):
        assert headers[-2:] == ["Finding Source", "Source File"]


def test_fixture_a27k_workbook_has_unchanged_table_topology_and_new_headers():
    raw, norm, data, manual, manifest = fixture()
    wb = G.create_base_workbook(data, manifest, manual, "A27K", "DEV", "", "", [])
    try:
        assert len(G.LITE_OUTPUT_LOADS) == 6
        for sheet in ("Vulnerability POAM", "Compliance POAM", "Application POAM", "Needs Classification"):
            assert [c.value for c in wb[sheet][1]][-2:] == ["Finding Source", "Source File"]
        assert G.es_validate_live_summary(wb) == []
    finally:
        wb.close()


def test_suppressed_fully_covered_is_source_only_even_if_suppressed():
    raw, *_ = fixture()
    ins = next(dict(r) for r in raw if r.get("Title") == "full-coverage")
    assert ins["Status"] == "SUPPRESSED"
    acas = [r for r in raw if r.get("Plugin ID") == "710001"]
    rows = G.normalize_rows(acas + [ins], {}, {})
    assert rows[-1]["ExpectedRoute"] == "Source Pivot Only"
    assert rows[-1]["RouteStatus"] == "Covered by ACAS"
    assert rows[-1]["RouteReason"] == "Covered by ACAS; suppressed in AWS Inspector"
    assert rows[-1]["Status"] == "Suppressed"
    assert "Suppressed in AWS Inspector" in rows[-1]["Flags"]
    tables, _ = G.build_lifecycle_tables(rows, [], [], run_date=dt.date(2027, 1, 1))
    assert len(tables["Vulnerability POAM"]) == 1
    assert all(r["Finding Source"] == "ACAS / Tenable" for r in tables["Vulnerability POAM"])


def test_suppressed_partial_coverage_stays_active_on_vuln_poam():
    raw, *_ = fixture()
    ins = next(dict(r) for r in raw if r.get("Title") == "suppressed-ec2")
    assert ins["Status"] == "SUPPRESSED"
    # At least one of its CVE/IP pairs is covered, but not every pair.
    acas = [r for r in raw if r.get("Plugin ID") == "710002"]
    rows = G.normalize_rows(acas + [ins], {}, {})
    assert rows[-1]["ExpectedRoute"] == "Vulnerability POAM"
    assert rows[-1]["Status"] == "Suppressed"
    assert "Suppressed in AWS Inspector" in rows[-1]["Flags"]
    assert rows[-1]["RouteReason"] == "Suppressed in AWS Inspector"
    tables, _ = G.build_lifecycle_tables(rows, [], [], run_date=dt.date(2027, 1, 1))
    suppress = [r for r in tables["Vulnerability POAM"] if r["Status"] == "Suppressed"]
    assert len(suppress) == 1 and suppress[0]["Synopsis"] == "suppressed-ec2"
    assert suppress[0]["DueDate"] and suppress[0]["SLAStatus"] != "Closed"
