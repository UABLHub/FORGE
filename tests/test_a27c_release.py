"""a27c (RC2 F3): release checks, provenance, the deferred Dev companion, and the runner."""
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from gate_fixture import gate
from test_rules import _load_generator

ROOT = Path(__file__).resolve().parents[1]


def _sums_tool():
    spec = importlib.util.spec_from_file_location("make_sha256sums", ROOT / "tools" / "make_sha256sums.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_sha256sums_cover_and_match_every_test_data_file():
    """R5 minor: SHA256SUMS omitted FORGE_A25_EDGE and nothing checked it. Regenerate with tools/make_sha256sums.py."""
    listed = {}
    for line in (ROOT / "testdata" / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        h, rel = re.fullmatch(r"([0-9a-f]{64})  (.+)", line).groups()
        listed[rel] = h
    on_disk = {p.relative_to(ROOT).as_posix() for p in (ROOT / "testdata").rglob("*") if p.is_file() and p.name != "SHA256SUMS"}
    assert set(listed) == on_disk, {"unlisted": sorted(on_disk - set(listed)), "missing": sorted(set(listed) - on_disk)}
    bad = [rel for rel, h in listed.items() if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != h]
    assert not bad
    assert any(rel.startswith("testdata/FORGE_A25_EDGE/inputs/") for rel in listed)
    assert "testdata/FORGE_A25_EDGE/expected_python.json" in listed
    assert (ROOT / "testdata" / "SHA256SUMS").read_text(encoding="ascii") == _sums_tool().render()


def test_runner_zip_hash_is_the_listed_one():
    runner = (ROOT / "tools" / "Run-ForgeDevTest.ps1").read_text(encoding="utf-8")
    zip_hash = re.search(r'\$ExpectedZipHash = "([0-9a-f]{64})"', runner).group(1)
    assert f"{zip_hash}  testdata/FORGE_PROD_MIRROR_Run01.zip" in (ROOT / "testdata" / "SHA256SUMS").read_text(encoding="ascii")


def test_runner_estimates_and_checks_are_current():
    """R5 minors: the runner said 20-25 min build / 60-70 min gate (A25C took ~2 min per refresh phase)."""
    runner = (ROOT / "tools" / "Run-ForgeDevTest.ps1").read_bytes()
    assert all(b < 128 for b in runner)  # PowerShell 5.1 reads BOM-less files as ANSI
    text = runner.decode("ascii")
    assert "20-25" not in text and "60-70" not in text and "~19 minutes" not in text
    assert "about 5-10 minutes" in text and "about 10-15 minutes" in text
    assert "testdata\\SHA256SUMS" in text and "Get-FileHash -LiteralPath $f" in text
    assert "$build.provenance" in text


def test_version_string_fits_the_gate():
    """The orchestrator sets VERSION = 'V25.1 LITE A27C' at integration."""
    assert gate.parse_version("V25.1 LITE A27C") == (27, "C") and 27 >= gate.MIN_LITE_PATCH
    name = f"FORGE_{gate.version_file_token('V25.1 LITE A27C')}_R01_PROD.xlsx"
    assert name == "FORGE_V25_1_LITE_A27C_R01_PROD.xlsx"
    g = _load_generator()
    built = f"FORGE_{'V25.1 LITE A27C'.replace('.', '_').replace(' ', '_')}_R01_PROD.xlsx"  # the generator's naming rule
    assert built == name
    for bad in ("V25.1 LITE RC2", "V25.1 LITE A26-RC1", "V26.0 LITE A27C", "V25.1 LITE A27"):
        assert gate.parse_version(bad) is None
    assert g.VERSION == "V25.1 LITE A27C" or gate.parse_version(g.VERSION) is not None


def test_fingerprint_is_the_same_in_generator_and_gate(tmp_path):
    g = _load_generator()
    for d in (ROOT / "testdata" / "FORGE_A25_EDGE" / "inputs", ROOT / "testdata" / "FORGE_A26A_INPUT_SAFETY" / "inputs"):
        assert g.a27c_input_manifest_fingerprint(d)["fingerprint"] == gate.input_manifest_fingerprint(d)
    reg = json.loads((ROOT / "testdata" / "FIXTURE_COVERAGE.json").read_text(encoding="utf-8"))
    fps = {fx["input_manifest_fingerprint"] for fx in reg["fixtures"]}
    assert gate.input_manifest_fingerprint(ROOT / "testdata" / "FORGE_A25_EDGE" / "inputs") in fps
    # location independent: the same files elsewhere give the same fingerprint
    import shutil
    shutil.copytree(ROOT / "testdata" / "FORGE_A25_EDGE" / "inputs", tmp_path / "elsewhere")
    assert gate.input_manifest_fingerprint(tmp_path / "elsewhere") == gate.input_manifest_fingerprint(ROOT / "testdata" / "FORGE_A25_EDGE" / "inputs")
    assert gate.lf_sha256(ROOT / "src" / "forge_lite.py") == g.a27c_lf_sha256(ROOT / "src" / "forge_lite.py")


def test_gate_result_records_provenance(tmp_path):
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, "-B", str(ROOT / "src" / "forge_lite.py"), "--input-dir", str(ROOT / "testdata" / "FORGE_A25_EDGE" / "inputs"),
                        "--out-dir", str(out), "--run-id", "PROV", "--environment", "TEST", "--static-only"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    res = json.loads(next(out.glob("*_GATE_RESULT.json")).read_text(encoding="utf-8"))
    p = res["provenance"]
    assert p["schema"] == gate.PROVENANCE_SCHEMA and p["run_id"] == "PROV" and p["version"] == res["version"]
    assert p["generator_sha256"] == hashlib.sha256((ROOT / "src" / "forge_lite.py").read_bytes()).hexdigest()
    assert p["generator_sha256_lf"] == gate.lf_sha256(ROOT / "src" / "forge_lite.py")
    assert p["input_manifest_fingerprint"] == gate.input_manifest_fingerprint(ROOT / "testdata" / "FORGE_A25_EDGE" / "inputs")
    assert re.fullmatch(r"[0-9a-f]{40}", p["candidate_commit"]) and isinstance(p["candidate_tree_dirty"], bool)
    assert re.fullmatch(r"[0-9a-f]{32}", p["build_id"]) and re.fullmatch(r"[0-9a-f]{64}", p["static_xlsx_sha256"])
    assert p["prod_workbook"] == "" and p["python_reference"] == ""  # static-only: no native artifacts to vouch for
    # a static preview is never accepted by the gate as a Dev candidate
    checks, _ = gate.check_identity(out / "x.xlsx", res, "m.json", None, repo_state={"head": p["candidate_commit"], "dirty": False})
    assert "build was releasable pending Dev-box gates (no hard build blockers)" in [c["check"] for c in checks if not c["pass"]]


def test_companion_is_deferred_to_the_gate(tmp_path):
    """ChatGPT minor: the build no longer replaces the Dev companion; the gate promotes it on PASS only."""
    g = _load_generator()
    src = __import__("inspect").getsource(g.main)
    assert "save_baseline_book(pending, baseline_rows, None, manual_rows)" in src
    assert "save_baseline_book(Path(metrics['baseline_book'])" not in src
    final = tmp_path / "FORGE_LITE_V25_Compliance_Baseline.xlsx"
    pending = g.a27c_pending_companion_path(final)
    assert pending.name == "FORGE_LITE_V25_Compliance_Baseline.PENDING_WORKFLOW_GATE.xlsx"
    final.write_bytes(b"old companion")
    pending.write_bytes(b"new companion")
    manifest = {"metrics": {"state_commit": "PENDING_WORKFLOW_GATE"},
                "provenance": {"companion_pending": str(pending), "companion_final": str(final),
                               "companion_pending_sha256": hashlib.sha256(b"new companion").hexdigest()}}
    # a changed pending file is refused
    bad = json.loads(json.dumps(manifest))
    bad["provenance"]["companion_pending_sha256"] = "0" * 64
    assert gate.promote_companion(bad)["status"] == "FAILED" and final.read_bytes() == b"old companion"
    res = gate.promote_companion(manifest)
    assert res["status"] == "PROMOTED"
    assert final.read_bytes() == b"new companion" and not pending.exists()
    assert (tmp_path / "FORGE_LITE_V25_Compliance_Baseline.previous.xlsx").read_bytes() == b"old companion"
    assert gate.promote_companion({"metrics": {"state_commit": "SKIPPED_RELEASE_BLOCKERS"}, "provenance": {}})["status"] == "NOTHING_PENDING"
    # the gate promotes only after PASS
    gsrc = (ROOT / "tools" / "dev_workflow_gate.py").read_text(encoding="utf-8")
    assert 'promote_companion(manifest) if rep["verdict"] == "PASS" else' in gsrc


def test_gate_recalculates_before_every_snapshot():
    """R5 minor / ChatGPT M11: MatchStatus was read before CalculateFull."""
    src = (ROOT / "tools" / "dev_workflow_gate.py").read_text(encoding="utf-8")
    body = src[src.index("    def check_point(wb, label):"):]
    body = body[:body.index("\n\n")]
    assert body.index("recalc(label)") < body.index("take_snapshot(wb, label)") < body.index("read_summary(wb, label)")
    assert src.count("check_point(wb, PHASES[") == 3
    assert "excel.CalculateFull()" in src and "XL_CALC_DONE" in src


def test_t3_clears_and_plants_a_sentinel_before_refresh_all():
    import inspect
    src = inspect.getsource(gate.child)
    start = src.index('t3_checkpoint("T3_PREPARE")')
    t3 = src[start:src.index("check_point(wb, PHASES[2])")]
    assert t3.index("clear_tables(wb, sentinel=True") < t3.index("run_refresh_all(wb, excel")
    assert 'sentinels_left(wb, checkpoint=t3_checkpoint' in t3
    assert 'out=t3["bindings_after"]' in t3
    # The inspection callback actually runs only after RefreshAll + verified completion barrier.
    refresh = inspect.getsource(gate.run_refresh_all)
    assert refresh.count("wb.RefreshAll()") == 1
    assert refresh.index("wb.RefreshAll()") < refresh.index('probe("quiet_confirmation")') < refresh.index("inspect()")


def test_patch_refuses_a_second_run(tmp_path):
    target = tmp_path / "forge_lite.py"
    target.write_text((ROOT / "src" / "forge_lite.py").read_text(encoding="utf-8"), encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "patches" / "a27c_gate_summary_release.py"), str(target)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode != 0 and "already applied" in (r.stdout + r.stderr)


def test_lo_helper_builds_a_valid_file_url(tmp_path):
    src = (ROOT / "tests" / "es_recalc_helper.py").read_text(encoding="utf-8")
    assert 'file://{profile}' not in src and "as_uri()" in src
    assert (tmp_path / "p").resolve().as_uri().startswith("file:///")


def test_sha256sums_order_is_platform_independent():
    """Windows Path objects sort case-insensitively; the tool must sort by the '/' path string."""
    from pathlib import PureWindowsPath
    rels = [rel for _, rel in _sums_tool().entries()]
    assert rels == sorted(rels)
    assert sorted(rels, key=PureWindowsPath) != rels  # the data really does order differently on Windows
