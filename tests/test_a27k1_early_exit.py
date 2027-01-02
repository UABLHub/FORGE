"""Regression contracts for A27K1's explicit lazy M branch and shared pair keys.

Not native M execution: Python behavior and generated-M structure checked here.
"""
from pathlib import Path
import importlib.util
import subprocess
import sys

import pytest

from test_a27k_inspector_routing import G, Q, acas, inspector, py_norm

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "tools/patches/a27k1_early_exit.py"
SPEC = importlib.util.spec_from_file_location("a27k1_patch", PATCH)
P = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P)


def recover_previous(name, final):
    """Reverse the follow-up independently; keep exact historical replay assertions."""
    if name not in P.PATCHES:
        return final
    before, after, anchors = P.PATCHES[name]
    assert P.digest(final) == after
    for old, new in reversed(anchors):
        assert final.count(new) == 1
        final = final.replace(new, old, 1)
    assert P.digest(final) == before
    return final


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_followup_exact_replay_and_refusal(tmp_path, newline):
    targets = {}
    for name in P.PATCHES:
        final = (ROOT / name).read_text(encoding="utf-8")
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(recover_previous(name, final), encoding="utf-8", newline=newline)
        targets[path] = final.encode("utf-8")
    def run():
        return subprocess.run([sys.executable, str(PATCH), str(tmp_path)], capture_output=True, text=True, timeout=30)
    first = run()
    assert first.returncode == 0, first.stderr
    assert all(p.read_bytes() == v for p, v in targets.items())
    second = run()
    assert second.returncode != 0 and "already applied" in second.stderr
    assert all(p.read_bytes() == v for p, v in targets.items())


def test_followup_tamper_refuses_without_write(tmp_path):
    name = "src/forge_lite.py"
    path = tmp_path / name
    path.parent.mkdir(parents=True)
    text = recover_previous(name, (ROOT / name).read_text(encoding="utf-8")) + "\n# changed base\n"
    path.write_text(text, encoding="utf-8")
    result = subprocess.run([sys.executable, str(PATCH), str(tmp_path)], capture_output=True, text=True, timeout=30)
    assert result.returncode != 0 and "base hash differs" in result.stderr
    assert path.read_bytes() == text.encode("utf-8")


def test_m_early_exit_wraps_entire_pair_work_inside_nonempty_branch():
    n = Q["qry_NormalizedSource"]
    guard = '    Result = if Table.IsEmpty(EC2) then Buffered else\n        let\n'
    before, branch = n.split(guard)
    assert before.endswith('MissingField.UseNull),IsEligibleEC2),\n')
    assert 'EC2 = Table.SelectRows(Table.SelectColumns(Buffered,{"_A27KInspectorType","ExpectedRoute","Status","CVE Source"},MissingField.UseNull),IsEligibleEC2)' in before
    assert 'IsEligibleEC2 = each [_A27KInspectorType]="AWS_EC2_INSTANCE" and [ExpectedRoute]="Vulnerability POAM" and [Status]<>"Closed" and [#"CVE Source"]="Scanner"' in before
    work, after = branch.split("        in RoutedResult,\n", 1)
    for operation in ("Indexed = Table.AddIndexColumn", "CandidateLists =", "fxA27KPairs(", "Table.ExpandListColumn(", "PairRows = Table.Buffer(", "Active =", "AcasPairs = Table.Buffer(", "Joined = Table.NestedJoin("):
        assert operation in work
        assert operation not in before and operation not in after
    assert 'Candidates = Table.SelectRows(Slim,IsEligibleEC2)' in work
    assert 'Covered0 = if Table.IsEmpty(PairRows) then #table({"_A27KRow"},{}) else' in work
    assert work.index("Covered0 = if Table.IsEmpty(PairRows)") < work.index("Active =")
    assert 'RoutedResult = if Table.IsEmpty(Covered) then Buffered else' in work


def test_acas_only_python_also_skips_pair_builder(monkeypatch):
    def unexpected(*args, **kwargs):
        raise AssertionError("ACAS-only input must not build coverage pairs")
    monkeypatch.setattr(G, "_a27k_pairs", unexpected)
    rows = py_norm([acas(ip=" 192.0.2.10")])
    assert len(rows) == 1 and rows[0]["ExpectedRoute"] == "Vulnerability POAM"


@pytest.mark.parametrize("acas_ip,inspector_ip", [
    (" 192.0.2.10", "192.0.2.10"),
    ("192.0.2.10", " 192.0.2.10 "),
    ("\t192.0.2.10\r\n", '[" 192.0.2.10 "]'),
])
def test_shared_trimmed_ipv4_pair_covers(acas_ip, inspector_ip):
    assert G._a27k_ipv4s(acas_ip) == G._a27k_ipv4s(inspector_ip) == ["192.0.2.10"]
    row = py_norm([inspector(ip=inspector_ip), acas(ip=acas_ip)])[0]
    assert (row["ExpectedRoute"], row["RouteStatus"], row["RouteReason"]) == (
        "Source Pivot Only", "Covered by ACAS", "Covered by ACAS")


@pytest.mark.parametrize("acas_ip,inspector_ip", [
    ("192.0.2.010", "192.0.2.10"),
    ("192.0.2.10", "192.0.2.010"),
    ("192.00.2.10", "192.00.2.10"),
])
def test_leading_zero_ipv4_never_proves_coverage(acas_ip, inspector_ip):
    assert not G._a27k_ipv4s(acas_ip) or not G._a27k_ipv4s(inspector_ip)
    row = py_norm([inspector(ip=inspector_ip), acas(ip=acas_ip)])[0]
    assert row["ExpectedRoute"] == "Vulnerability POAM"


def test_m_both_pair_sides_share_trim_and_no_leading_zero_validation():
    ipv4 = Q["fxA27KIPv4s"]
    pairs = Q["fxA27KPairs"]
    normalized = Q["qry_NormalizedSource"]
    assert 't = fxSafeText(value)' in ipv4
    assert 'List.Transform(parsed,each fxSafeText(_))' in ipv4
    assert 'Text.Trim(Text.From(val))' in Q["fxSafeText"]
    assert 'Text.Length(x) = 1 or not Text.StartsWith(x,"0")' in ipv4
    assert 'Number.FromText(x,"en-US") <= 255' in ipv4
    assert 'not List.AllTrue(List.Transform(tokens,each Valid(_))) then {}' in ipv4
    assert 'ips = fxA27KIPv4s(ip)' in pairs
    for source in ("Candidates", "Active"):
        assert f'Table.SelectColumns({source},' in normalized
    candidate = next(line for line in normalized.splitlines() if "CandidateLists =" in line)
    acas_side = next(line for line in normalized.splitlines() if "AcasLists =" in line)
    assert 'each fxA27KPairs([CVE],[IP])' in candidate and 'each fxA27KPairs([CVE],[IP])' in acas_side
