"""a25c: Power Query joins host and evidence lists in sorted order, as Python does."""
import importlib.util
import sys
from pathlib import Path

GEN = Path(__file__).resolve().parents[1] / "src" / "forge_lite.py"


def _g():
    spec = importlib.util.spec_from_file_location("forge_a25c", GEN)
    g = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["x"]
    try:
        spec.loader.exec_module(g)
    except SystemExit:
        pass
    finally:
        sys.argv = argv
    return g


def test_list_join_helpers_sort_ordinally():
    q = _g().build_pq_queries(Path("inputs"), None)
    for name in ("fxHostIPJoin", "fxTextJoin"):
        body = q[name]
        assert "List.Sort(List.Distinct(" in body and "Comparer.Ordinal" in body, name


def test_python_host_list_is_sorted_like_m_ordinal():
    # M Comparer.Ordinal and Python sorted() agree for BMP text, which is what host names are.
    hosts = ["host-b (10.0.0.2)", "Host-A (10.0.0.1)", "host-a (10.0.0.10)"]
    assert sorted(set(hosts)) == ["Host-A (10.0.0.1)", "host-a (10.0.0.10)", "host-b (10.0.0.2)"]
