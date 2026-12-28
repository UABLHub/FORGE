"""A24 topology and watchdog assertions; desktop Excel remains the native proof."""
import copy
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_dev_gate import gate, good_report, EXP
from test_rules import comp, run_build, static_workbook

ROOT = Path(__file__).resolve().parents[1]


def generator():
    spec = importlib.util.spec_from_file_location('forge_a24', ROOT / 'src' / 'forge_lite.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_queries_still_exist_without_worksheet_loads(tmp_path):
    g = generator()
    assert g.LITE_OUTPUT_LOADS == {q: (s, t) for q, s, t in gate.A24_ORDER}
    assert g.LITE_CONNECTION_ONLY_OUTPUTS == {q: (s, t) for q, s, t in gate.CONNECTION_ONLY}
    queries = g.build_pq_queries(tmp_path)
    assert set(g.LITE_CONNECTION_ONLY_OUTPUTS) <= queries.keys()
    assert 'qry_NormalizedSource' in queries['qry_VulnerabilityPOAM']
    assert 'qry_NormalizedSource' in queries['qry_CompliancePOAM']
    for formula in queries.values():
        assert 'Name="tblNormalizedSource"' not in formula
        assert 'Name="tblRouteReconciliation"' not in formula
    assert g._clean_build_integrity_gate()['no_query_reads_a_loaded_output_table']


def test_static_reference_and_manifest(tmp_path):
    run_build(tmp_path, comp_rows=[comp('900001', 'High', 'FAILED')])
    result_path = next((tmp_path / 'out').glob('*_GATE_RESULT.json'))
    result = json.loads(result_path.read_text())
    assert result['version'].startswith('V25.1 LITE A2')
    assert gate.load_plan(result_path) == (gate.A24_ORDER, gate.CONNECTION_ONLY)
    assert result['metrics']['compliance_poam'] == 1
    import openpyxl
    wb = openpyxl.load_workbook(static_workbook(tmp_path / 'out'))
    try:
        for _, sheet, table in gate.CONNECTION_ONLY:
            assert table in wb[sheet].tables  # diagnostics retained only in static reference
        assert wb['Executive Summary']['C52'].value == 'CONNECTION ONLY'
        assert wb['Executive Summary']['C53'].value == 'CONNECTION ONLY'
    finally:
        wb.close()
    result['metrics']['loaded_query_outputs'].pop('qry_CompliancePOAM')
    result_path.write_text(json.dumps(result))
    with pytest.raises(ValueError, match='six-load contract'):
        gate.load_plan(result_path)


def test_intermediate_connections_excluded_without_touching_loads():
    g = generator()
    conns = [SimpleNamespace(Name=n, RefreshWithRefreshAll=True) for n in
             ['Query - qry_NormalizedSource', 'qry_RouteReconciliation', 'Query - qry_CompliancePOAM']]
    g._exclude_intermediate_refresh_connections_com(SimpleNamespace(Connections=conns))
    assert [c.RefreshWithRefreshAll for c in conns] == [False, False, True]


def test_watchdog_hard_deadline_survives_heartbeat():
    assert not gate.timeout_reason(100, 99, 0, 600, 120)
    assert 'hard budget' in gate.timeout_reason(121, 120, 0, 600, 120)
    assert 'STALLED' in gate.timeout_reason(701, 100, None, 600, 120)


def strict_report():
    exp = {q: EXP.get(q, 0) for q, _, _ in gate.A24_ORDER}
    rep = good_report()
    rep['environment'].update(fast_combine_as_built=False, fast_combine_after_reopen=False,
                              list_object_source_types={q: 3 for q in exp})
    for when in ('as_built', 'after_reopen'):
        rep['environment']['connection_only_' + when] = {q: {'query_exists': True, 'table_count': 0, 'independent_refresh': []} for q, _, _ in gate.CONNECTION_ONLY}
    for label in gate.PHASES[:2]:
        rep['tests'][label] = [s for s in rep['tests'][label] if s['query'] in exp]
    rep['tests']['T2_counts_after_clear'] = {q: 0 for q in exp}
    rep['tests'][gate.PHASES[2]]['counts'] = exp.copy()
    rep['parity_by_phase'] = {phase: copy.deepcopy(rep['parity']) for phase in gate.PHASES}
    # a26d: a strict run also proves the live Executive Summary equals Python after every phase.
    rep['exec_summary_expected'] = {'values': {'workload.source_rows': 100, 'tracker.overall': 'PASS'},
                                    'cells': {'workload.source_rows': 'A12', 'tracker.overall': 'H45'}}
    rep['exec_summary_by_phase'] = {phase: {'calculation_mode': -4105, 'calculation_state': 0, 'seconds': 0.2,
                                            'values': {'workload.source_rows': 100.0, 'tracker.overall': 'PASS'}} for phase in gate.PHASES}
    return rep, exp


def test_strict_gate_requires_every_phase_and_loaded_table():
    rep, exp = strict_report()
    failed = lambda: [c['check'] for c in gate.verdict(rep, exp, 180, 900, gate.A24_ORDER, gate.CONNECTION_ONLY, strict_phase=True) if not c['pass']]
    assert failed() == []
    rep['parity_by_phase'].pop(gate.PHASES[0])
    rep['tests'][gate.PHASES[2]]['counts'].pop('qry_RawSource')
    rep['tests']['T2_counts_after_clear']['qry_RawSource'] = 'ERROR'
    rep['environment']['connection_only_after_reopen']['qry_NormalizedSource']['table_count'] = 1
    f = failed()
    assert any('parity' in k for k in f)
    assert 'T3 counts include every loaded table' in f
    assert 'Clear leaves no data in query tables' in f
    assert 'qry_NormalizedSource connection-only after_reopen' in f


def test_parity_checks_poam_id_and_date_like_evidence(tmp_path):
    import openpyxl
    ref = tmp_path / 'reference.xlsx'
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    hdr = ['POAMRowKey', 'POAM ID', 'Plugin Output', 'LastModified']
    row = ['key', 'VUL00001', '2026-01-01 evidence A', 'generated timestamp']
    for sheet in gate.PARITY_SHEETS.values():
        ws = wb.create_sheet(sheet)
        ws.append(hdr)
        ws.append(row)
    wb.save(ref)
    snap = {q: {'header': hdr, 'rows': [row.copy()]} for q in gate.PARITY_SHEETS}
    snap['qry_VulnerabilityPOAM']['rows'][0][1] = 'VUL99999'
    snap['qry_CompliancePOAM']['rows'][0][2] = '2026-01-01 evidence B'
    snap['qry_ComplianceBaseline']['rows'][0][3] = 'another timestamp'
    result = gate.compare_parity(snap, ref)
    assert result['qry_VulnerabilityPOAM']['only_python'] == 1
    assert result['qry_CompliancePOAM']['only_power_query'] == 1
    assert result['qry_ComplianceBaseline']['only_python'] == 0
