"""A27L3 buffer-only experiment: query invariants, not a native timing result."""
import pytest

from test_rules import _load_generator

G = _load_generator()

OLD = ("    Normalized = Table.FromRecords(List.Transform(Records, each Make(_))),\n"
       "    Buffered = Table.Buffer(Normalized)\nin Buffered")
NEW = ("    Normalized = Table.FromRecords(List.Transform(Records, each Make(_)))\n"
       "in Normalized")


def base_queries(path="inputs"):
    q = G._a27j_info_vulnerability(G._a27j_raw_parameter(
        G._a27b_patch_queries(dict(G._a27b_prev_build_pq_queries(path))), path))
    return G._a27l_signal_queries(G._a27j_cve_queries(q))


def test_only_wide_normalization_buffer_removed():
    before = base_queries()
    after = G.build_pq_queries("inputs")
    assert before.keys() == after.keys()
    assert [k for k in before if before[k] != after[k]] == ["qry_NormalizedSource"]
    b = before["qry_NormalizedSource"]
    a = after["qry_NormalizedSource"]
    assert b.count(OLD) == 1
    assert a == b.replace(OLD, NEW, 1)
    assert "Table.Buffer(" not in a
    assert "Table.ToRecords(Src)" in a  # isolated from A27L2's experiment
    assert len(G.LITE_OUTPUT_LOADS) == 6
    assert "pInputFolder" not in G.LITE_OUTPUT_LOADS


@pytest.mark.parametrize("name", [
    "fxAssignPOAMIds", "fxResolveManualMatches", "fxResolveBaselineMatches",
    "fxOverlayManualState", "qry_VulnerabilityPOAM", "qry_CompliancePOAM",
    "qry_ApplicationPOAM", "qry_ComplianceBaseline", "qry_RouteReconciliation",
])
def test_existing_group_boundaries_unchanged(name):
    before = base_queries()[name]
    after = G.build_pq_queries("inputs")[name]
    assert "Table.Buffer(" in before
    assert after == before


@pytest.mark.parametrize("tamper", [
    lambda n: n.replace("Table.Buffer(Normalized)", "Normalized", 1),
    lambda n: n.replace("Table.FromRecords(List.Transform(Records, each Make(_)))", "other", 1),
    lambda n: n.replace("in Buffered", "in Other", 1),
    lambda n: n + "\n" + OLD,
])
def test_refuses_drift_or_second_application(tamper):
    q = base_queries()
    q["qry_NormalizedSource"] = tamper(q["qry_NormalizedSource"])
    with pytest.raises(RuntimeError, match="anchor"):
        G._a27l3_narrow_buffer_queries(q)


def test_static_gate_and_parameter_boundary():
    q = G.build_pq_queries("inputs")
    assert q["qry_RawSource"].count("Folder.Files(pInputFolder)") == 1
    assert G._a27j_literal_parameter(q["pInputFolder"])
    assert "Excel.CurrentWorkbook" not in q["qry_NormalizedSource"]
    assert G._clean_build_integrity_gate()["a26b_headers_resolved_once_at_schema_level"]
