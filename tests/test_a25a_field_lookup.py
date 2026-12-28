from pathlib import PureWindowsPath
from test_rules import _load_generator


def test_field_lookups_raise_no_error():
    g = _load_generator()
    q = g.build_pq_queries(PureWindowsPath(r"C:\ACAS\Run01"), None)
    for name in ("fxFirstField", "fxRecordFieldOrDefault", "fxInferRemediation"):
        assert "Record.FieldOrDefault" in q[name], name
        assert "try Record.Field(r" not in q[name], name
    # The outer try stays, so an error-valued field still maps to the default as before.
    assert "try Record.FieldOrDefault(r, _, null) otherwise null" in q["fxFirstField"]
    assert "try Record.FieldOrDefault(r, fieldName, defaultOut) otherwise defaultOut" in q["fxRecordFieldOrDefault"]
    assert q["fxInferRemediation"].count('Safe(try Record.FieldOrDefault(r,_,"") otherwise "")') == 3
    assert g._clean_build_integrity_gate()["pq_field_lookups_raise_no_error"] is True
