"""A27L diagnostic signal pruning adversarial fixtures (Python rule tests and M contract).

No native M execution here. Evidence is deliberately long, includes quoted commas and
newlines, and has significant tokens at the tail: only *diagnostic* overlays may
stop using it, never scanner results, control extraction, CAT or the full evidence key.
"""
import csv

import pytest

from test_rules import _load_generator, vuln


G = _load_generator()
Q = G.build_pq_queries("inputs")
# ~6300 characters, multi-record CSV stress and beyond the 500/3000-unit cutoffs.
PADDING = ('synthetic scanner observation, "quoted", continuation without a signal\n' * 96)


@pytest.mark.parametrize("column,marker,engine", [
    ("Database Name", "asset_data", "Database"),
    ("Plugin Name", "MiXeD mSsQl version", "SQL Server"),
    ("Synopsis", "oRaClE update", "Oracle"),
    ("Description", PADDING + "PoStGrEs service", "PostgreSQL"),
    ("Technology", "MySqL", "MySQL"),
    ("Platform", "MongoDB", "MongoDB"),
    ("Policy Name", "Database monitoring", "Database"),
])
def test_named_database_signals_are_case_insensitive_and_not_prefix_truncated(column, marker, engine):
    raw = vuln("900031", "High", output=PADDING)
    raw[column] = marker
    norm = G.normalize_rows([raw], {}, {})[0]
    assert norm["TechnicalDomain"] == "Database"
    assert norm["DatabaseOverlay"] == "TRUE"
    assert norm["Database Technology"] == engine
    assert norm["ExpectedRoute"] == "Vulnerability POAM"


@pytest.mark.parametrize("column,marker", [
    ("Application", "A generic business app"),
    ("App Name", "Portal"),
    ("Application URL", "https://example.invalid"),
    ("Product", "A Web ApPlIcAtIoN"),
    ("Package Name", "bRoWsEr"),
    ("Technology", "/aPpLiCaTiOn/"),
])
def test_named_application_signals_have_same_diagnostic_semantics(column, marker):
    raw = vuln("900032", "High", output=PADDING)
    raw[column] = marker
    norm = G.normalize_rows([raw], {}, {})[0]
    assert norm["ApplicationContext"] == "TRUE"
    assert norm["TechnicalDomain"] == "Application"
    assert norm["ExpectedRoute"] == "Vulnerability POAM"


@pytest.mark.parametrize("column", ["Notes", "Irrelevant vendor field", "SourcePath", "Plugin Output"])
def test_no_unproven_evidence_or_arbitrary_field_creates_domain_overlay(column):
    plain = vuln("900033", "High", output=PADDING)
    marked = dict(plain)
    marked[column] = PADDING + "oRaClE WEB APPLICATION BROWSER"
    a, b = G.normalize_rows([plain, marked], {}, {})
    for r in (a, b):
        assert r["ApplicationContext"] == ""
        assert r["TechnicalDomain"] == "General"
        assert r["DatabaseOverlay"] == ""
        assert r["Database Technology"] == ""
        assert r["ExpectedRoute"] == "Vulnerability POAM"
    # These keys and statuses cannot change on non-evidence edits; the evidence
    # key MUST still change when actual Plugin Output is modified.
    assert a["FindingKey"] == b["FindingKey"] and a["Status"] == b["Status"]
    assert (a["EvidenceVariantKey"] != b["EvidenceVariantKey"]) == (column == "Plugin Output")
    # Long equal prefixes preserve the established POAM grouping key.
    assert a["POAMRowKey"] == b["POAMRowKey"]


def test_database_diagnostic_has_precedence_when_both_signals_exist():
    row = dict(vuln("900038", "High", output=PADDING), Product="Web application", DBMS="PostgreSQL")
    norm = G.normalize_rows([row], {}, {})[0]
    assert norm["ApplicationContext"] == "TRUE"
    assert norm["TechnicalDomain"] == "Database"
    assert norm["Database Technology"] == "PostgreSQL"
    assert norm["ExpectedRoute"] == "Vulnerability POAM"


@pytest.mark.parametrize("value", ["X", PADDING, "0"])
def test_d3_unknown_nonmetadata_fields_are_not_blank(value):
    rr = {"SourceFile": "scanner.csv", "SourcePath": "/inputs", "SourceRow": 1, "ImportStatus": "Imported",
          "ImportError": "", "vendor custom unknown header": value}
    norm = G.normalize_rows([rr], {}, {})[0]
    assert norm["ExpectedRoute"] == "Needs Classification"
    assert norm["RouteReason"] != G.A27B_REASON_BLANK


@pytest.mark.parametrize("blank", ["", " \t\r\n", None])
def test_d3_metadata_placeholder_and_blank_unknown_field_are_blank(blank):
    rr = {"SourceFile": "scanner.csv", "SourcePath": "/inputs", "SourceRow": 1, "ImportStatus": "ERROR",
          "ImportError": "Unrecognized report", "vendor custom unknown header": blank}
    norm = G.normalize_rows([rr], {}, {})[0]
    assert norm["ExpectedRoute"] == "Source Pivot Only"
    assert norm["RouteReason"] == G.A27B_REASON_BLANK


def test_cve_scan_ignores_late_evidence_but_reads_entire_named_context():
    raw = dict(vuln("900034", "High", output=PADDING + "CVE-2026-9999"), CVE="")
    raw["Description"] = PADDING + "CVE-2026-1234"
    r = G.normalize_rows([raw], {}, {})[0]
    assert (r["CVE"], r["Referenced CVEs"], r["CVE Source"]) == ("", "CVE-2026-1234", "Referenced in text")
    assert r["ExpectedRoute"] == "Vulnerability POAM"
    assert r["Plugin ID"] == "900034"
    raw["CVE"] = "CVE-2026-2345"
    r = G.normalize_rows([raw], {}, {})[0]
    assert (r["CVE"], r["Referenced CVEs"], r["CVE Source"]) == ("CVE-2026-2345", "", "Scanner")


def test_late_controls_cat_result_and_evidence_identity_survive_quoted_multiline_csv(tmp_path):
    # Neither a 500-unit POAM grouping prefix nor an unproven signal-prefix
    # optimization may change the late compliance control or Result: token.
    rows = [{"Scanner": "SCC", "Scan Type": "Compliance Benchmark", "Plugin ID": "900035",
             "Rule Title": "Synthetic requirement", "Severity": "High", "Compliance Result": "FAILED",
             "Plugin Text": PADDING + "CCI-123456\nCAT II\nResult: FAILED\n" + tail,
             "IP Address": "192.0.2.10", "First Observed": "2026-12-01",
             "Fix Text": "Apply approved remediation"}
            for tail in ("variant-A", "variant-B")]
    src = tmp_path / "synthetic.csv"
    with src.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    imported, manifest = G.load_source_rows(tmp_path)
    assert len(imported) == 2 and manifest[0]["Rows"] == 2
    assert [r["Plugin Text"] for r in imported] == [r["Plugin Text"] for r in rows]
    norm = G.normalize_rows(imported, {}, {})
    for r, raw in zip(norm, rows):
        assert r["Control Reference"] == "CCI-123456"
        assert r["CAT"] == "CAT II"
        assert r["Scanner Result"] == "FAILED"
        assert r["Scanner Result Validation"] == "PASS"
        assert r["Plugin Output"] == raw["Plugin Text"]
        assert r["ExpectedRoute"] == "Compliance POAM"
    assert norm[0]["POAMRowKey"] == norm[1]["POAMRowKey"]
    assert norm[0]["EvidenceVariantKey"] != norm[1]["EvidenceVariantKey"]


def test_remediation_fallback_to_unknown_header_not_silently_removed():
    # Existing free-text remediation discovery is intentionally a separate
    # contract: arbitrary fields no longer trigger *diagnostic domain*, but
    # old fallback can still recover an operator's recommendation.
    raw = {"Plugin ID": "900036", "Severity": "High", "Scanner": "ACAS",
           "Unknown Notes": "Upgrade to the fixed version 1.2.3"}
    r = G.normalize_rows([raw], {}, {})[0]
    assert r["RemediationSteps"]


def test_generated_m_keeps_cve_and_full_evidence_processing_separate():
    n = Q["qry_NormalizedSource"]
    begin = n.index("referencedCves0 = ")
    end = n.index("referencedCves =", begin)
    assert "Plugin Output" not in n[begin:end] and "Plugin Text" not in n[begin:end]
    assert all(f'"{f}"' in n[begin:end] for f in G._A26B_CVE_TEXT_FIELDS)
    assert "output = fxFirstField" in n
    # Control fallback to raw evidence remains unbounded.
    ctrl = Q["fxParseControlReference"]
    assert 'fxControlFromText(fxFirstField(r,{"Plugin Output","Plugin Text"' in ctrl
    assert "Text.Start(" not in ctrl
    assert "Lines.FromText" in Q["fxScannerResult"]
    assert "Text.Start(" not in Q["fxScannerResult"]
    assert "AnyCueValues" in Q["fxInferRemediation"]
    assert "allText = Text.Upper(Text.Start(Text.Combine(" not in n
    assert "appContextText = Text.Upper(Text.Combine(" not in n
