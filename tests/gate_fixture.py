"""a27c: a complete, passing Dev-gate report (every mandatory schema section) for verdict tests.

No Excel and no build: every section holds the values a correct run produces for `counts`.
Tests mutate one thing and assert exactly which checks fail.
"""
import copy
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("gate", ROOT / "tools" / "dev_workflow_gate.py")
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)

EXP = {"qry_RawSource": 100, "qry_NeedsClassification": 0, "qry_VulnerabilityPOAM": 20, "qry_CompliancePOAM": 7,
       "qry_ApplicationPOAM": 0, "qry_ComplianceBaseline": 5}
CF_KEYS = [f"{s}!{c}" for s in gate.OPERATOR_SHEETS for c in ("Severity", "Status")]


def summary_values(counts):
    """Executive Summary values a correct workbook shows for these table counts (business-rule consistent)."""
    v = {k: 0 for k in gate.REQUIRED_SUMMARY_METRICS}
    for tbl, q in gate.SUMMARY_TABLES.items():
        v[f"tracker.{tbl}.rows"] = counts[q]
        v[f"tracker.{tbl}.status"] = "LOADED"
    vul, com, app = counts["qry_VulnerabilityPOAM"], counts["qry_CompliancePOAM"], counts["qry_ApplicationPOAM"]
    base, nc = counts["qry_ComplianceBaseline"], counts["qry_NeedsClassification"]
    v.update({"tracker.overall": "PASS", "workload.source_rows": counts["qry_RawSource"], "workload.source_files": 3,
              "workload.vulnerability_poam_open_rows": vul, "workload.compliance_poam_open_rows": com,
              "workload.application_poam_rows": app, "routing.needs_classification": nc, "routing.route_exceptions": nc,
              "compliance.baseline_rows": base, "vulnerability.open_rows.high": vul, "vulnerability.open_rows.listed_severities": vul,
              "compliance.open_rows.cat_ii": com, "compliance.open_rows.listed_cats": com,
              "sla.vulnerability.overdue": vul, "sla.total.overdue": vul, "sla.overdue.all_poams": vul,
              "vulnerability.open_plugins": min(vul, 4), "compliance.open_plugins": min(com, 2), "compliance.open_controls": min(com, 3),
              "compliance.baseline_plugins": min(base, 2), "compliance.baseline_controls": min(base, 1)})
    for ratio, op, bl in (("compliance.completion_by_plugin", "compliance.open_plugins", "compliance.baseline_plugins"),
                          ("compliance.completion_by_control", "compliance.open_controls", "compliance.baseline_controls")):
        v[ratio] = 0 if v[op] + v[bl] == 0 else round(v[bl] / (v[op] + v[bl]), 4)
    return v


def complete_report(counts=None):
    counts = dict(counts or EXP)
    order = gate.A24_ORDER
    steps = [{"query": q, "seconds": 3.0, "rows": counts[q], "error": ""} for q, _, _ in order]
    values = summary_values(counts)
    cells = {k: f"Z{i}" for i, k in enumerate(values, start=1)}
    binding = {q: {"connection": f"Query - {q}", "refresh_with_refresh_all": True, "command_text": f"SELECT * FROM [{q}]",
                   "refresh_date": "", "bound": True} for q, _, _ in order}
    parity_ok = {q: {"columns": ["POAMRowKey"], "missing_in_excel": [], "extra_in_excel": [], "python_rows": 1, "power_query_rows": 1,
                     "only_python": 0, "only_power_query": 0, "excel_error_cells": 0, "sample_only_python": [], "sample_only_power_query": [],
                     "exact_text": True, "schema_order_match": True, "poam_order_match": True} for q in gate.PARITY_SHEETS}
    raw_ok = {"columns": 18, "missing_in_excel": [], "extra_in_excel": [], "python_rows": counts["qry_RawSource"],
              "power_query_rows": counts["qry_RawSource"], "only_python": 0, "only_power_query": 0}
    return {
        "identity_checks": [{"check": "synthetic identity (see test_a27c_gate_verdict for the real checks)", "pass": True, "detail": ""}],
        "environment": {"macros": "disabled (prod-like)", "fast_combine_as_built": False, "fast_combine_under_test": False,
                        "fast_combine_after_reopen": False, "list_object_source_types": {q: 3 for q, _, _ in order},
                        **{f"query_surfaces_{w}": [[s, t] for _, s, t in order] for w in ("as_built", "after_reopen")},
                        **{f"extra_query_refresh_{w}": [] for w in ("as_built", "after_reopen")},
                        **{f"connection_only_{w}": {q: {"query_exists": True, "table_count": 0, "independent_refresh": []}
                                                    for q, _, _ in gate.CONNECTION_ONLY} for w in ("as_built", "after_reopen")}},
        "errors": [], "expected_source": "x_GATE_RESULT.json", "python_reference": "x_PYTHON_REFERENCE.xlsx",
        "tests": {"T1_refresh_in_order": copy.deepcopy(steps), "T2_clear_save_reopen_refresh": copy.deepcopy(steps),
                  "T2_counts_after_clear": {q: 0 for q, _, _ in order},
                  "T3_refresh_all": {"seconds": 30, "still_refreshing": [], "probe_errors": [], "counts": dict(counts),
                                     "post_snapshot_refreshing": [], "post_snapshot_probe_errors": {},  # a27h (H03)
                                     "refresh_mode": "as_built_sync", "refreshall_returned": True, "async_drain_required": False, "async_drain_completed": False,
                                     "completion_verified": True, "complete": True, "refresh_attempt_finished": True, "calculation_state": 0, "timed_out": False,
                                     "sentinel_value": gate.SENTINEL + "test-marker", "sentinel_planted": {q: True for q, _, _ in order}, "sentinel_left": [],
                                     "bindings_before": copy.deepcopy(binding), "bindings_after": copy.deepcopy(binding)},
                  "conditional_formatting": {k: {"count": 5, "formulas": ['="High"', '=AND(F2<>"",NOT(OR(F2="High",F2="Low")))']}
                                             for k in CF_KEYS}},
        "cf_expected": list(CF_KEYS),
        "native_health_by_phase": {p: {q: {"rows": n, "error_cells": 0, "import_errors": 0,
                                          **({"source_data_rows": n} if q == "qry_RawSource" else {})}
                                        for q, n in {**counts, "_manual_state": 0}.items()}
                                   for p in gate.PHASES},
        "parity_mode": "exact_stable_cells",
        "parity_by_phase": {p: copy.deepcopy(parity_ok) for p in gate.PHASES},
        "raw_parity_by_phase": {p: dict(raw_ok) for p in gate.PHASES},
        "build_input_safety": {"import_errors": [], "zero_source_rows": False, "input_files": 3,
                               "source_data_rows": counts["qry_RawSource"]},
        "manual_state_expected": [],
        "manual_state_by_phase": {p: {"match": True, "excel": [], "python": [], "excel_count": 0, "python_count": 0, "errors": []}
                                  for p in gate.PHASES},
        "exec_summary_expected": {"values": values, "cells": cells},
        "exec_summary_by_phase": {p: {"calculation_mode": gate.XL_CALC_AUTOMATIC, "calculation_state": gate.XL_CALC_DONE, "seconds": 0.3, "read_errors": [], "used_range_error_cells": 0,
                                      "values": {k: (float(x) if isinstance(x, int) else x) for k, x in values.items()}}
                                  for p in gate.PHASES},
    }


def failed_checks(rep, exp=EXP, order=None):
    return [c["check"] for c in gate.verdict(rep, exp, 180, 900, order or gate.A24_ORDER, gate.CONNECTION_ONLY, strict_phase=True)
            if not c["pass"]]
