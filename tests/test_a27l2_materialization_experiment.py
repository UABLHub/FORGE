"""Opt-in A27L2 experiment: static checks, not M execution or native timing proof."""
import re
from pathlib import Path

import pytest

from test_rules import _load_generator

G = _load_generator()


def before(path="inputs"):
    # A27J final query suite without the isolated materialization experiment.
    return G._a27l_signal_queries(G._a27j_cve_queries(G._a27j_info_vulnerability(
        G._a27j_raw_parameter(G._a27b_patch_queries(
            dict(G._a27b_prev_build_pq_queries(path))), path))))


def test_experiment_changes_only_materialization_preserves_make_and_exact_schema():
    old = before()
    exp = G.build_pq_queries("inputs")
    assert old.keys() == exp.keys()
    assert [name for name in old if old[name] != exp[name]] == ["qry_NormalizedSource"]
    n0, n = old["qry_NormalizedSource"], exp["qry_NormalizedSource"]
    make = "    Make = (r as record) as record =>"
    original_body = n0[n0.index(make):n0.index("    Normalized = Table.FromRecords")]
    expanded_body = n[n.index(make):n.index("    NormInputNames = ")]
    assert original_body == expanded_body
    assert n[:n.index(make)] == n0[:n0.index(make)].replace(G._A27L2_RECORDS_ANCHOR, "")
    schema = re.search(r'NormRecordFields = \{([^\n]+)\},', n).group(1)
    names = tuple(x[1:-1] for x in schema.split(","))
    assert len(names) == len(set(names)) == 61
    assert names == G._A27L2_NORMALIZED_FIELDS
    # Old Make record contains the same ordered field names; regex is independent
    # of the generator's bracket-depth/quoted-name checker and exact for this Make.
    record = original_body[original_body.index("[SourceFamily="):]
    old_names = re.findall(r'(?:\[|,)\s*(#"(?:[^"]|"")*"|[A-Za-z_]\w*)\s*=', record)
    old_names = tuple(x[2:-1].replace('""', '"') if x.startswith('#"') else x for x in old_names)
    assert names == old_names
    assert "Table.ToRecords(" not in n and "Table.FromRecords(" not in n
    assert n.count("Table.ExpandRecordColumn(") == 1
    assert n.count("Table.Buffer(") == n0.count("Table.Buffer(") == 1
    assert "Table.Buffer(Normalized)" in n
    assert n.endswith("in if Table.IsEmpty(Buffered) then #table({}, {}) else Buffered")
    assert len(G.LITE_OUTPUT_LOADS) == 6
    assert "pInputFolder" not in G.LITE_OUTPUT_LOADS
    assert G._clean_build_integrity_gate()["a26b_headers_resolved_once_at_schema_level"]


@pytest.mark.parametrize("columns", [
    [],
    ["Plugin ID", "CVE", "SourceFamily", "Plugin Output"],
    ["__FORGE_NORM_0", "__forge_norm_1", "__FORGE_NORM_2", "Plugin ID", "CVE"],
    ["__forge_norm_" + str(i) for i in range(279)],
])
def test_record_column_collision_and_projection_model(columns):
    """Independent Python model; actual Excel expand needs native validation."""
    q = G.build_pq_queries("inputs")["qry_NormalizedSource"]
    assert "NormInputNames = List.Buffer(Table.ColumnNames(Src))" in q
    assert "{0..List.Count(NormInputNames)}" in q
    assert "List.Contains(NormInputNames, _, Comparer.OrdinalIgnoreCase)" in q
    assert "Packed = Table.SelectColumns(Table.AddColumn(Src, NormRecordName, Make, type record), {NormRecordName})" in q
    assert "Table.ExpandRecordColumn(Packed, NormRecordName, NormRecordFields, NormRecordFields)" in q
    occupied = {c.casefold() for c in columns}
    candidate = next("__FORGE_NORM_" + str(i) for i in range(len(columns) + 1)
                     if ("__FORGE_NORM_" + str(i)).casefold() not in occupied)
    # Model the old Make result, including normalized outputs whose names overlap
    # the raw headers. Projecting to the one record before expand prevents clashes.
    row = dict.fromkeys(columns, "untrusted raw value")
    normalized_record = dict.fromkeys(G._A27L2_NORMALIZED_FIELDS, "computed value")
    row[candidate] = normalized_record
    expanded = dict(row[candidate])
    assert tuple(expanded) == G._A27L2_NORMALIZED_FIELDS
    assert set(expanded.values()) == {"computed value"}
    assert candidate.casefold() not in occupied


@pytest.mark.parametrize("modify", [
    lambda n: n.replace("SourceFamily=family", "DifferentFamily=family", 1),
    lambda n: n.replace("SourceProvenance=provenance,", "", 1),
    lambda n: n.replace("SourceFamily=family,", "SourceFamily=family,Extra=\"x\",", 1),
    lambda n: n.replace("    Records = Table.ToRecords(Src),", "    OtherRecords = Table.ToRecords(Src),", 1),
    lambda n: n.replace("Buffered = Table.Buffer(Normalized)", "Buffered = Normalized"),
])
def test_experiment_refuses_if_anchors_or_schema_drift(modify):
    q = before()
    q["qry_NormalizedSource"] = modify(q["qry_NormalizedSource"])
    with pytest.raises(RuntimeError):
        G._a27l2_materialize_normalized(q)
