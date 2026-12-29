"""a27c / a27e: the Dev gate rejects unhealthy or incomplete native runs and reports Python parity differences.

Adopted from R5's review test (review_r5_gate_verdict.py): build the mirror statically (the native build
copies this same static workbook to *_PYTHON_REFERENCE.xlsx), fake a perfect Excel run from it, and
feed the gate's real parent-side code: identity (check_identity), parity (evaluate: operator tables,
Needs Classification, Raw Source against the Python lane's own import, Manual State) and verdict.
Then inject one defect at a time; native health failures are hard, Python differences advisory (D9),
and the report names the check in either case.

The fake native artifacts carry VERSION 'V25.1 LITE A27C', the string the orchestrator sets at
integration (the static build here still says A25G; only names and the manifest are rewritten).
"""
import copy
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import openpyxl
import pytest

from gate_fixture import gate

ROOT = Path(__file__).resolve().parents[1]
VERSION = "V25.1 LITE A27C"
TOKEN = "V25_1_LITE_A27C"


def _static_build(input_dir, out):
    r = subprocess.run([sys.executable, "-B", str(ROOT / "src" / "forge_lite.py"), "--input-dir", str(input_dir), "--out-dir", str(out),
                        "--run-id", "R01", "--environment", "DEV", "--static-only"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    assert r.returncode == 0, r.stderr[-2000:]
    return next(out.glob("*_GATE_RESULT.json")), next(out.glob("*_STATIC-FALLBACK.xlsx"))


def _nativeize(gate_json, static, out):
    """Rename/patch the static build into the artifacts a successful native A27C build leaves."""
    m = json.loads(gate_json.read_text(encoding="utf-8"))
    prod = out / f"FORGE_{TOKEN}_R01_PROD.xlsx"
    ref = out / f"FORGE_{TOKEN}_R01_PYTHON_REFERENCE.xlsx"
    shutil.copy2(static, prod)
    shutil.copy2(static, ref)
    m["version"] = VERSION
    m.update(release_status="RELEASABLE_PENDING_DEV_BOX_GATES", release_blockers=[], release_advisories=[], artifact_mode="NATIVE_PQ_XLSM")
    p = m["provenance"]
    p.update(version=VERSION, candidate_tree_dirty=False, prod_workbook=str(prod), prod_workbook_sha256=gate.file_sha256(prod),
             python_reference=str(ref), python_reference_sha256=gate.file_sha256(ref),
             static_xlsx_sha256=gate.file_sha256(ref))  # natively, the reference is a byte copy of the stage xlsx
    manifest = out / f"FORGE_{TOKEN}_R01_GATE_RESULT.json"
    manifest.write_text(json.dumps(m), encoding="utf-8")
    return {"manifest": manifest, "prod": prod, "ref": ref, "input": Path(p["input_dir"]),
            "repo_state": {"head": p["candidate_commit"], "dirty": False}}


@pytest.fixture(scope="module")
def mirror(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("a27c_mirror")
    with zipfile.ZipFile(ROOT / "testdata" / "FORGE_PROD_MIRROR_Run01.zip") as z:
        z.extractall(tmp)
    out = tmp / "out"
    return _nativeize(*_static_build(tmp / "Run01_PROD_MIRROR", out), out)


@pytest.fixture(scope="module")
def zero_compliance(tmp_path_factory):
    """A valid dataset with no compliance scans: the mirror's 12 vulnerability files only."""
    tmp = tmp_path_factory.mktemp("a27c_zero_comp")
    with zipfile.ZipFile(ROOT / "testdata" / "FORGE_PROD_MIRROR_Run01.zip") as z:
        z.extractall(tmp)
    src = tmp / "Run01_PROD_MIRROR"
    inp = tmp / "vuln_only"
    inp.mkdir()
    for f in sorted(src.glob("*_tenable_vuln_*.csv")):
        shutil.copy2(f, inp / f.name)
    out = tmp / "out"
    return _nativeize(*_static_build(inp, out), out)


def _sheet_snapshot(ref, sheet):
    wb = openpyxl.load_workbook(ref, read_only=True, data_only=True)
    try:
        rows = list(wb[sheet].iter_rows(values_only=True))
    finally:
        wb.close()
    hdr = [str(h or "") for h in rows[0]]
    n = len([h for h in hdr if h]) if sheet == "Manual State" else len(hdr)
    while n and hdr[n - 1] == "":
        n -= 1
    body = [["" if v is None else v for v in r[:n]] if sheet == "Manual State" else list(r[:n]) for r in rows[1:]]
    return {"header": hdr[:n], "rows": body}


def excel_snapshot(b):
    """What a correct native run's tables hold (as COM returns them: numbers as floats)."""
    snap = {q: _sheet_snapshot(b["ref"], sheet) for q, sheet in gate.PARITY_SHEETS.items()}
    snap["_manual_state"] = _sheet_snapshot(b["ref"], "Manual State")
    raw = gate.python_raw_reference(b["input"])
    cols = raw["columns"]
    rows = []
    for r in raw["rows"]:
        row = [r.get(c) for c in cols]
        row[cols.index("SourceRow")] = float(r["SourceRow"])
        row[cols.index("SourcePath")] = str(r["SourcePath"]) + "\\"  # Folder.Files path form; compared without it
        rows.append(row)
    snap[gate.RAW_QUERY[0]] = {"header": list(cols), "rows": rows}
    return snap


def perfect_run(b):
    manifest = json.loads(b["manifest"].read_text(encoding="utf-8"))
    expected, src = gate.find_expected(b["prod"], str(b["manifest"]))
    order, retired = gate.load_plan(src)
    expected = {q: n for q, n in expected.items() if q in {x[0] for x in order}}
    identity_checks, identity = gate.check_identity(b["prod"], manifest, src, str(b["ref"]), repo_state=b["repo_state"])
    summary = gate.load_summary_expectations(src)
    steps = [{"query": q, "seconds": 30.0, "rows": expected[q], "error": ""} for q, _, _ in order]
    binding = {q: {"connection": f"Query - {q}", "refresh_with_refresh_all": True, "command_text": f"SELECT * FROM [{q}]",
                   "refresh_date": "", "bound": True} for q, _, _ in order}
    cf_expected = gate.cf_expectation(b["ref"])
    rep = {
        "identity_checks": identity_checks, "identity": identity,
        "environment": {"macros": "disabled (prod-like)", "fast_combine_as_built": False, "fast_combine_under_test": False,
                        "fast_combine_after_reopen": False, "list_object_source_types": {q: 3 for q, _, _ in order},
                        **{f"query_surfaces_{w}": [[s, t] for _, s, t in order] for w in ("as_built", "after_reopen")},
                        **{f"extra_query_refresh_{w}": [] for w in ("as_built", "after_reopen")},
                        **{f"connection_only_{w}": {q: {"query_exists": True, "table_count": 0, "independent_refresh": []} for q, _, _ in retired}
                           for w in ("as_built", "after_reopen")}},
        "tests": {"T1_refresh_in_order": copy.deepcopy(steps), "T2_clear_save_reopen_refresh": copy.deepcopy(steps),
                  "T2_counts_after_clear": {q: 0 for q, _, _ in order},
                  "T3_refresh_all": {"seconds": 130.0, "still_refreshing": [], "probe_errors": [], "counts": dict(expected),
                                     "post_snapshot_refreshing": [], "post_snapshot_probe_errors": {},  # a27h (H03)
                                     "refresh_mode": "as_built_sync", "refreshall_returned": True, "async_drain_required": False, "async_drain_completed": False,
                                     "completion_verified": True, "complete": True, "refresh_attempt_finished": True, "calculation_state": 0, "timed_out": False,
                                     "sentinel_value": gate.SENTINEL + "test-marker", "sentinel_planted": {q: True for q, _, _ in order}, "sentinel_left": [],
                                     "bindings_before": copy.deepcopy(binding), "bindings_after": copy.deepcopy(binding)},
                  "conditional_formatting": {k: {"count": 5, "formulas": ['=$I2="Open"', '=AND($I2<>"",NOT(OR($I2="Open",$I2="Closed")))']}
                                             for k in cf_expected}},
        "cf_expected": cf_expected, "errors": [], "expected_source": src, "python_reference": str(b["ref"]),
        "build_input_safety": manifest["metrics"].get("input_safety"), "exec_summary_expected": summary,
        "exec_summary_by_phase": {p: {"values": {k: (float(v) if isinstance(v, int) else v) for k, v in summary["values"].items()},
                                      "calculation_mode": gate.XL_CALC_AUTOMATIC, "calculation_state": gate.XL_CALC_DONE, "seconds": 2.0, "read_errors": [], "used_range_error_cells": 0}
                                  for p in gate.PHASES},
        "coverage": gate.coverage_for(manifest["provenance"]["input_manifest_fingerprint"]),
    }
    snap = excel_snapshot(b)
    raw_ref = gate.python_raw_reference(b["input"])
    gate.evaluate(rep, manifest, str(b["ref"]), order, {p: copy.deepcopy(snap) for p in gate.PHASES}, raw_ref)
    return {"rep": rep, "expected": expected, "order": order, "retired": retired, "snap": snap, "manifest": manifest, "raw_ref": raw_ref}


def run(ctx, rep=None):
    checks = gate.verdict(rep if rep is not None else ctx["rep"], ctx["expected"], 180, 2400, ctx["order"], ctx["retired"], strict_phase=True)
    return checks, [c["check"] for c in checks if not c["pass"]]


@pytest.fixture(scope="module")
def ctx(mirror):
    return perfect_run(mirror)


def mutated(ctx, fn):
    rep = copy.deepcopy(ctx["rep"])
    fn(rep)
    return run(ctx, rep)[1]


def reparse(ctx, rep, phase, fn):
    """Change one phase's Excel snapshot and re-run the real comparisons for it."""
    snaps = {p: copy.deepcopy(ctx["snap"]) for p in gate.PHASES}
    fn(snaps[phase])
    gate.evaluate(rep, ctx["manifest"], rep["python_reference"], ctx["order"], snaps, ctx["raw_ref"])


# ---------------------------------------------------------------- a correct run passes
def test_correct_mirror_run_passes_with_every_section(ctx):
    checks, failed = run(ctx)
    assert failed == [], failed[:8]
    sections = {c["section"] for c in checks}
    assert set(gate.SCHEMA_SECTIONS) <= sections
    # full row parity: 4 operator tables + Needs Classification + Raw Source in all 3 phases
    names = [c["check"] for c in checks]
    for p in gate.PHASES:
        for q in gate.PARITY_SHEETS:
            assert f"parity {q} rows match Python ({p})" in names
        assert f"Raw Source rows match the Python import ({p})" in names
        assert f"Executive Summary satisfies the business rules ({p})" in names
    # the mirror is a declared fixture: its positive coverage is checked
    assert ctx["rep"]["coverage"]["name"].startswith("FORGE_PROD_MIRROR_Run01")
    assert "declared coverage: qry_CompliancePOAM has at least 1 rows (FORGE_PROD_MIRROR_Run01 (testdata/FORGE_PROD_MIRROR_Run01.zip))" in names
    raw = ctx["rep"]["raw_parity_by_phase"]["T3_refresh_all"]
    assert raw["python_rows"] == raw["power_query_rows"] == 10923 and raw["columns"] >= 18


def test_valid_zero_compliance_run_passes(zero_compliance):
    """ChatGPT M10: a valid dataset with no compliance scans passes when Python also says zero."""
    z = perfect_run(zero_compliance)
    assert z["expected"]["qry_CompliancePOAM"] == 0 and z["expected"]["qry_ComplianceBaseline"] == 0
    assert z["rep"]["coverage"] is None  # unknown input set: parity only
    checks, failed = run(z)
    assert failed == [], failed[:8]
    # A declared fixture's shortfall remains visible but is advisory when both lanes had zero.
    z["rep"]["coverage"] = {"name": "mirror", "min_rows": {"qry_CompliancePOAM": 1}}
    checks, failed = run(z)
    assert failed == ["declared coverage: qry_CompliancePOAM has at least 1 rows (mirror)"]
    assert not gate.hard_failures(checks)


# ---------------------------------------------------------------- missing sections and phases fail
@pytest.mark.parametrize("key, check", [
    ("identity_checks", "identity checks ran (provenance, workbook, reference, commit, inputs)"),
    ("raw_parity_by_phase", "Raw Source parity ran after T1_refresh_in_order"),
    ("manual_state_expected", "build manifest carries the Manual State expectation"),
    ("manual_state_by_phase", "Manual State comparison ran after T2_clear_save_reopen_refresh"),
    ("build_input_safety", "build manifest carries the input-safety section"),
    ("cf_expected", "conditional-formatting expectation derived from the Python reference"),
    ("exec_summary_expected", "build manifest carries the live Executive Summary's Python values"),
    ("parity_by_phase", "row-by-row parity ran after T3_refresh_all"),
])
def test_missing_section_fails(ctx, key, check):
    failed = mutated(ctx, lambda r: r.pop(key))
    assert check in failed, failed


SECTION_DATA = {
    "identity": lambda r: r.pop("identity_checks"),
    "environment": lambda r: r.__setitem__("environment", {}),
    "loaded_outputs": None,  # expectations come from the manifest: see test_missing_loaded_output_fails
    "phases": lambda r: [r["tests"].pop(k) for k in ("T1_refresh_in_order", "T2_clear_save_reopen_refresh", "T2_counts_after_clear", "T3_refresh_all")],
    "t3_freshness": lambda r: [r["tests"]["T3_refresh_all"].pop(k) for k in ("sentinel_planted", "sentinel_left", "bindings_before", "bindings_after")],
    "parity": lambda r: [r.pop(k) for k in ("parity_by_phase", "parity_mode")],
    "raw_source_parity": lambda r: r.pop("raw_parity_by_phase"),
    "input_safety": lambda r: r.pop("build_input_safety"),
    "native_health": lambda r: r.pop("native_health_by_phase"),
    "manual_state": lambda r: [r.pop(k) for k in ("manual_state_expected", "manual_state_by_phase")],
    "conditional_formatting": lambda r: [r.pop("cf_expected"), r["tests"].pop("conditional_formatting")],
    "executive_summary": lambda r: [r.pop(k) for k in ("exec_summary_expected", "exec_summary_by_phase")],
}


@pytest.mark.parametrize("section", [s for s in gate.SCHEMA_SECTIONS if SECTION_DATA[s]])
def test_missing_section_never_drops_out_of_the_count(ctx, section):
    """B07: RC1 passed 132/132 with Input Safety, Manual State and CF sections absent. Now removing all
    evidence for a section leaves a FAILING check in that section (never zero checks)."""
    rep = copy.deepcopy(ctx["rep"])
    SECTION_DATA[section](rep)
    checks = gate.verdict(rep, ctx["expected"], 180, 2400, ctx["order"], ctx["retired"])
    assert any(c["section"] == section and not c["pass"] for c in checks), section
    assert any(not c["pass"] for c in checks)


def test_schema_check_catches_a_section_with_no_checks(ctx, monkeypatch):
    """If a future edit stopped a section from emitting checks, the schema check still fails it."""
    monkeypatch.setattr(gate, "SCHEMA_SECTIONS", gate.SCHEMA_SECTIONS + ("future_section",))
    assert run(ctx)[1] == ["schema forge-dev-gate/3: section 'future_section' present"]


@pytest.mark.parametrize("phase", gate.PHASES)
def test_missing_phase_fails(ctx, phase):
    def drop(r):
        r["exec_summary_by_phase"].pop(phase)
        r["parity_by_phase"].pop(phase)
        r["raw_parity_by_phase"].pop(phase)
        r["manual_state_by_phase"].pop(phase)
        if phase == "T3_refresh_all":
            r["tests"]["T3_refresh_all"] = {}
        else:
            r["tests"].pop(phase)
    failed = mutated(ctx, drop)
    assert f"Executive Summary read after {phase}" in failed
    assert f"row-by-row parity ran after {phase}" in failed
    assert f"Raw Source parity ran after {phase}" in failed
    assert f"Manual State comparison ran after {phase}" in failed
    assert (f"{phase} completed" if phase != "T3_refresh_all" else "T3 Refresh All completed") in failed


def test_missing_loaded_output_fails(ctx):
    failed = mutated(ctx, lambda r: r["tests"]["T3_refresh_all"]["counts"].pop("qry_NeedsClassification"))
    assert "T3 counts include every loaded table" in failed
    rep = copy.deepcopy(ctx["rep"])
    exp = dict(ctx["expected"])
    exp.pop("qry_ApplicationPOAM")
    failed = [c["check"] for c in gate.verdict(rep, exp, 180, 2400, ctx["order"], ctx["retired"]) if not c["pass"]]
    assert "every loaded output has a Python reference count" in failed


# ---------------------------------------------------------------- Excel errors and business rules
@pytest.mark.parametrize("err", [-2146826265, -2146826281, "#REF!", "#DIV/0!"])
def test_summary_error_is_hard_only_for_native_error_type(ctx, err):
    key = "compliance.open_plugins"
    failed = mutated(ctx, lambda r: r["exec_summary_by_phase"]["T2_clear_save_reopen_refresh"]["values"].__setitem__(key, err))
    assert "Executive Summary live values equal Python (T2_clear_save_reopen_refresh)" in failed
    assert "Executive Summary satisfies the business rules (T2_clear_save_reopen_refresh)" in failed
    # Native COM errors are hard; textual lookalikes are not actual error cells.
    rp = copy.deepcopy(ctx["rep"])
    rp["exec_summary_by_phase"]["T2_clear_save_reopen_refresh"]["values"][key] = err
    hard = gate.hard_failures(run(ctx, rp)[0])
    assert bool(hard) == isinstance(err, int)


def test_native_error_still_fails_even_if_python_expected_it(ctx):
    """Excel #DIV/0! equal to a Python-'expected' #DIV/0! is still a FAIL (correctness, not parity)."""
    def both(r):
        r["exec_summary_expected"]["values"]["compliance.open_plugins"] = "#DIV/0!"
        for p in gate.PHASES:
            r["exec_summary_by_phase"][p]["values"]["compliance.open_plugins"] = -2146826281
    failed = mutated(ctx, both)
    assert "Python's Executive Summary values satisfy the business rules" in failed
    assert all(f"Executive Summary live values equal Python ({p})" in failed for p in gate.PHASES)


def test_summary_business_rules(ctx):
    v = ctx["rep"]["exec_summary_expected"]["values"]
    assert gate.summary_rule_violations(v) == []
    bad = dict(v, **{"vulnerability.open_rows.listed_severities": v["vulnerability.open_rows.listed_severities"] + 1})
    assert any("severity total" in x for x in gate.summary_rule_violations(bad))
    assert any("not a non-negative whole count" in x for x in gate.summary_rule_violations(dict(v, **{"compliance.open_plugins": 1.5})))
    assert any("not a non-negative whole count" in x for x in gate.summary_rule_violations(dict(v, **{"routing.import_issues": -1})))
    assert any("exceeds" in x for x in gate.summary_rule_violations(dict(v, **{"compliance.open_plugins": 10 ** 6})))
    assert any("tracker.overall" in x for x in gate.summary_rule_violations(dict(v, **{"tracker.overall": "CHECK PQ"})))
    counts = dict(ctx["expected"], qry_VulnerabilityPOAM=1)
    assert any("gate counted" in x for x in gate.summary_rule_violations(v, counts))
    missing = dict(v)
    missing.pop("manual.conflict_not_applied")
    rep = copy.deepcopy(ctx["rep"])
    rep["exec_summary_expected"]["values"] = missing
    assert "Executive Summary has every required metric" in run(ctx, rep)[1]


def test_match_status_error_fails_even_if_python_expected_it(ctx):
    def ms(snap):
        s = snap["_manual_state"]
        s["rows"][0][s["header"].index("MatchStatus")] = -2146826265  # COM error int
    rep = copy.deepcopy(ctx["rep"])
    reparse(ctx, rep, "T1_refresh_in_order", ms)
    assert "Manual State MatchStatus equals Python (T1_refresh_in_order)" in run(ctx, rep)[1]
    assert "native _manual_state has no Excel error cells (T1_refresh_in_order)" in [c["check"] for c in gate.hard_failures(run(ctx, rep)[0])]
    r = gate.compare_manual_state({"header": ["MatchStatus"], "rows": [["#REF!"]]}, ["#REF!"])
    assert r["match"] is False and r["errors"]


# ---------------------------------------------------------------- stale T3 fails
def test_stale_t3_fails(ctx):
    failed = mutated(ctx, lambda r: r["tests"]["T3_refresh_all"].__setitem__("sentinel_left", ["qry_ApplicationPOAM"]))
    assert failed == ["T3 Refresh All replaced every loaded table (no sentinel left)"]
    failed = mutated(ctx, lambda r: r["tests"]["T3_refresh_all"]["bindings_after"]["qry_CompliancePOAM"].__setitem__("refresh_with_refresh_all", False))
    assert failed == ["every loaded connection refreshes with Refresh All and is bound to its query (bindings_after)"]
    failed = mutated(ctx, lambda r: r["tests"]["T3_refresh_all"]["bindings_before"]["qry_RawSource"].__setitem__("bound", False))
    assert failed == ["every loaded connection refreshes with Refresh All and is bound to its query (bindings_before)"]
    failed = mutated(ctx, lambda r: r["tests"]["T3_refresh_all"].pop("sentinel_planted"))
    assert failed == ["T3 sentinel planted in every loaded table before Refresh All"]
    # where Excel exposes RefreshDate, an unchanged date is advisory when marker proof succeeded
    def same_date(r):
        for w in ("bindings_before", "bindings_after"):
            r["tests"]["T3_refresh_all"][w]["qry_VulnerabilityPOAM"]["refresh_date"] = "2026-12-28 10:00:00"
    rep = copy.deepcopy(ctx["rep"])
    same_date(rep)
    c = run(ctx, rep)[0]
    assert not gate.hard_failures(c)
    assert [x["check"] for x in gate.advisory_failures(c)] == ["T3 qry_VulnerabilityPOAM connection RefreshDate advanced"]


# ---------------------------------------------------------------- parity defects fail
def test_raw_source_and_needs_classification_rows_are_compared(ctx):
    def raw_cell(snap):
        raw = snap[gate.RAW_QUERY[0]]
        raw["rows"][5][raw["header"].index("Plugin Output")] += " changed"
    rep = copy.deepcopy(ctx["rep"])
    reparse(ctx, rep, "T2_clear_save_reopen_refresh", raw_cell)
    assert run(ctx, rep)[1] == ["Raw Source rows match the Python import (T2_clear_save_reopen_refresh)"]

    def raw_drop_col(snap):
        raw = snap[gate.RAW_QUERY[0]]
        i = raw["header"].index("CVE")
        raw["header"].pop(i)
        for row in raw["rows"]:
            row.pop(i)
    rep = copy.deepcopy(ctx["rep"])
    reparse(ctx, rep, "T1_refresh_in_order", raw_drop_col)
    assert run(ctx, rep)[1] == ["Raw Source has every Python column (T1_refresh_in_order)"]

    def nc_row(snap):
        nc = snap["qry_NeedsClassification"]
        nc["rows"].append(["x"] * len(nc["header"]))
    rep = copy.deepcopy(ctx["rep"])
    # A true native extra row is advisory if the actual count report agrees with its snapshot.
    rep["tests"]["T3_refresh_all"]["counts"]["qry_NeedsClassification"] += 1
    reparse(ctx, rep, "T3_refresh_all", nc_row)
    checks, failed = run(ctx, rep)
    assert "parity qry_NeedsClassification rows match Python (T3_refresh_all)" in failed
    assert not gate.hard_failures(checks)

    def poam_error(snap):
        v = snap["qry_VulnerabilityPOAM"]
        v["rows"][0][v["header"].index("Flags")] = -2146826273
    rep = copy.deepcopy(ctx["rep"])
    reparse(ctx, rep, "T1_refresh_in_order", poam_error)
    f = run(ctx, rep)[1]
    assert "native qry_VulnerabilityPOAM has no Excel error cells (T1_refresh_in_order)" in f


def test_r5_defect_classes_still_fail(ctx):
    """R5's injected defects: summary #REF!, Manual calculation, missing summary phase, missing Flags column, swapped rows."""
    some_key = "workload.source_rows"
    assert mutated(ctx, lambda r: r["exec_summary_by_phase"]["T3_refresh_all"]["values"].__setitem__(some_key, -2146826265))
    assert mutated(ctx, lambda r: r["exec_summary_by_phase"]["T1_refresh_in_order"].__setitem__("calculation_mode", -4135))
    assert mutated(ctx, lambda r: r["exec_summary_by_phase"].pop("T2_clear_save_reopen_refresh"))

    def drop_flags(snap):
        v = snap["qry_VulnerabilityPOAM"]
        i = v["header"].index("Flags")
        v["header"].pop(i)
        for row in v["rows"]:
            row.pop(i)
    rep = copy.deepcopy(ctx["rep"])
    reparse(ctx, rep, "T1_refresh_in_order", drop_flags)
    assert "parity qry_VulnerabilityPOAM has every Python column (T1_refresh_in_order)" in run(ctx, rep)[1]

    def swap(snap):
        rows = snap["qry_VulnerabilityPOAM"]["rows"]
        rows[0], rows[1] = rows[1], rows[0]
    rep = copy.deepcopy(ctx["rep"])
    reparse(ctx, rep, "T3_refresh_all", swap)
    assert run(ctx, rep)[1] == ["parity qry_VulnerabilityPOAM POAM row order matches Python (T3_refresh_all)"]


# ---------------------------------------------------------------- identity: stale or unrelated artifacts are rejected
def _identity_failures(b, manifest=None, workbook=None, reference=None, repo_state=None, generator=None):
    m = manifest or json.loads(b["manifest"].read_text(encoding="utf-8"))
    checks, _ = gate.check_identity(workbook or b["prod"], m, str(b["manifest"]), str(reference or b["ref"]),
                                    repo_state=repo_state or b["repo_state"], generator_path=generator)
    return [c["check"] for c in checks if not c["pass"]]


def test_identity_of_a_correct_build_passes(mirror):
    assert _identity_failures(mirror) == []


def test_unrelated_reference_is_rejected(mirror, zero_compliance):
    assert _identity_failures(mirror, reference=zero_compliance["ref"]) == [
        "Python reference is the build's own (SHA-256), not stale or unrelated"]


def test_unrelated_or_stale_manifest_and_workbook_are_rejected(mirror, zero_compliance, tmp_path):
    # the other build's workbook with this manifest (name check passes: same version and run ID)
    assert _identity_failures(mirror, workbook=zero_compliance["prod"]) == ["workbook under test is the build's _PROD.xlsx (SHA-256)"]
    # a manifest from an older build (no provenance) is rejected outright
    m = json.loads(mirror["manifest"].read_text(encoding="utf-8"))
    m.pop("provenance")
    assert _identity_failures(mirror, manifest=m) == ["build manifest carries provenance (forge-build-provenance/1)"]
    # a build with blockers, or a static preview, is not a Dev candidate
    m = json.loads(mirror["manifest"].read_text(encoding="utf-8"))
    m["release_blockers"] = ["native_build_not_certified"]
    m["release_status"] = "NOT_RELEASABLE"
    assert _identity_failures(mirror, manifest=m) == ["build was releasable pending Dev-box gates (no hard build blockers)"]
    # Native artifact built successfully but legacy manifest has a Python-only blocker: advisory.
    m["release_blockers"] = ["executive_summary_live_values_differ_from_python"]
    c, _ = gate.check_identity(mirror["prod"], m, str(mirror["manifest"]), str(mirror["ref"]), repo_state=mirror["repo_state"])
    assert not gate.hard_failures(c)
    assert [x["check"] for x in gate.advisory_failures(c)] == ["Python-only build blockers (D9 advisory)"]
    # different commit, dirty trees
    assert _identity_failures(mirror, repo_state={"head": "0" * 40, "dirty": False}) == [
        "build commit recorded and equal to this checkout's HEAD"]
    assert _identity_failures(mirror, repo_state=dict(mirror["repo_state"], dirty=True)) == [
        "build and gate trees were clean (no local edits to src/ or tools/)"]
    # a different generator file (LF-normalised hash differs) is rejected; a CRLF copy of the same one is not
    crlf = tmp_path / "forge_lite.py"
    crlf.write_bytes((ROOT / "src" / "forge_lite.py").read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    assert _identity_failures(mirror, generator=crlf) == []
    crlf.write_bytes(crlf.read_bytes() + b"# edited\r\n")
    assert _identity_failures(mirror, generator=crlf) == ["generator here equals the build's (SHA-256, line endings normalised)"]


def test_stale_input_folder_is_rejected(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("a27c_stale")
    inp = tmp / "in"
    inp.mkdir()
    shutil.copy2(ROOT / "testdata" / "FORGE_A25_EDGE" / "inputs" / "01-vulnerability-both-aliases.csv", inp / "a.csv")
    b = _nativeize(*_static_build(inp, tmp / "out"), tmp / "out")
    assert _identity_failures(b) == []
    with open(inp / "a.csv", "ab") as f:
        f.write(b"\n")
    assert _identity_failures(b) == ["input folder unchanged since the build (manifest fingerprint)"]


@pytest.mark.parametrize("version, ok", [("V25.1 LITE A27C", True), ("V25.1 LITE A26E", False), ("V25.1 LITE RC2", False),
                                         ("V25.1 LITE A27", False), ("V26.0 LITE A27C", False)])
def test_version_regex_and_strict_mode(mirror, version, ok):
    """The orchestrator sets 'V25.1 LITE A27C': it parses strictly; anything else fails identity loudly
    (RC1 fell back to a weaker legacy parity mode for an unparsable version)."""
    m = json.loads(mirror["manifest"].read_text(encoding="utf-8"))
    m["version"] = m["provenance"]["version"] = version
    failed = _identity_failures(mirror, manifest=m)
    assert ("version string parses strictly (V25.1 LITE A<nn><X>)" not in failed) is ok
    assert gate.parse_version("V25.1 LITE A27C") == (27, "C")
    assert gate.lite_patch_version({"version": "V25.1 LITE A27C"}) == 27
    assert gate.version_file_token("V25.1 LITE A27C") == TOKEN
