"""a25d: the amber fallback CF rule passes Operator, as the working value rules do."""
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "src" / "forge_lite.py").read_text(encoding="utf-8")


def test_fallback_rule_passes_operator_first():
    first = SRC.index("Add(Type=2, Operator=3, Formula1=fb_formula)")
    assert first < SRC.index("Add(2, 3, fb_formula)") < SRC.index("Add(Type=2, Formula1=fb_formula)")


def test_fallback_failure_still_recorded():
    assert "all FormatConditions.Add forms failed" in SRC
    assert "_CF_FALLBACK_FAILURES.append({'sheet': ws.Name, 'column': h, 'error': str(fb_exc)[:200]})" in SRC


def test_gate_requires_amber_rule():
    import importlib.util
    gp = Path(__file__).resolve().parents[1] / "tools" / "dev_workflow_gate.py"
    spec = importlib.util.spec_from_file_location("gate_a25d", gp)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    src = gp.read_text(encoding="utf-8")
    assert 'amber unexpected-value rule on' in src and '"NOT(OR(" in str(f).upper()' in src
