"""A25 native gate rejects differences hidden by legacy normalized comparisons."""
import copy
import datetime as dt
import json
from pathlib import Path

import openpyxl
import pytest
from test_dev_gate import gate
from test_a24_load_topology import strict_report


def fixture(tmp_path):
    ref = tmp_path / 'reference.xlsx'
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    snapshots = {}
    for query, sheet in gate.PARITY_SHEETS.items():
        ws = wb.create_sheet(sheet)
        is_poam = query != 'qry_ComplianceBaseline'
        header = (['POAM ID'] if is_poam else []) + ['POAMRowKey', 'Plugin Output', 'Host (IP)', 'EvidenceVariantKeyList', 'DueDate', 'LastModified']
        rows = [([f'VUL0000{i}'] if is_poam else []) + [f'k{i}', f'  evidence {i}  ', 'host1; host2', 'a; b', '2026-12-28', 'reference'] for i in (1, 2)]
        ws.append(header)
        for row in rows:
            ws.append(row)
        snapshots[query] = {'header': header, 'rows': [r.copy() for r in rows]}
        for row in snapshots[query]['rows']:
            row[-2] = dt.datetime(2026, 12, 28)
            row[-1] = 'refreshed'
    wb.save(ref)
    return ref, snapshots


def test_exact_text_and_list_order_not_masked(tmp_path):
    ref, snap = fixture(tmp_path)
    same = gate.compare_parity(snap, ref, exact=True)
    assert all(r['only_python'] == r['only_power_query'] == 0 and r['schema_order_match'] and r['poam_order_match'] for r in same.values())
    snap['qry_VulnerabilityPOAM']['rows'][0][2] = 'evidence 1'
    snap['qry_CompliancePOAM']['rows'][0][3] = 'host2; host1'
    snap['qry_ComplianceBaseline']['rows'][0][3] = 'b; a'
    legacy = gate.compare_parity(snap, ref)
    assert all(not r['only_python'] and not r['only_power_query'] for r in legacy.values())
    exact = gate.compare_parity(snap, ref, exact=True)
    assert all(exact[q]['only_python'] == exact[q]['only_power_query'] == 1 for q in ('qry_VulnerabilityPOAM','qry_CompliancePOAM','qry_ComplianceBaseline'))


def test_exact_poam_order_and_schema(tmp_path):
    ref, snap = fixture(tmp_path)
    snap['qry_VulnerabilityPOAM']['rows'].reverse()
    snap['qry_ComplianceBaseline']['rows'].reverse()
    app = snap['qry_ApplicationPOAM']
    app['header'] = list(reversed(app['header']))
    app['rows'] = [list(reversed(r)) for r in app['rows']]
    res = gate.compare_parity(snap, ref, exact=True)
    assert not res['qry_VulnerabilityPOAM']['poam_order_match']
    assert res['qry_ComplianceBaseline']['poam_order_match']  # ledger row multiset
    assert not res['qry_ApplicationPOAM']['schema_order_match']
    assert all(not r['only_python'] and not r['only_power_query'] for r in res.values())
    report, exp = strict_report()
    report['parity_mode'] = 'exact_stable_cells'
    report['parity_by_phase'] = {phase: copy.deepcopy(res) for phase in gate.PHASES}
    failed = [c['check'] for c in gate.verdict(report, exp, 180, 900, gate.A24_ORDER, gate.CONNECTION_ONLY, strict_phase=True) if not c['pass']]
    assert any('POAM row order matches Python' in s and 'qry_VulnerabilityPOAM' in s for s in failed)
    assert any('column order matches Python' in s and 'qry_ApplicationPOAM' in s for s in failed)


def test_a25_manifest_missing_is_rejected(tmp_path):
    path = tmp_path / 'gate.json'
    for version in ('V25.1 LITE A25', 'V25.1 LITE A25B', 'V25.1 LITE A25C'):
        path.write_text(json.dumps({'version': version, 'metrics': {}}))
        with pytest.raises(ValueError, match='six-load contract'):
            gate.load_plan(path)


def test_date_only_representation_not_arbitrary_truncation():
    assert gate.exact_value('DueDate', dt.datetime(2026, 12, 28)) == '2026-12-28'
    assert gate.exact_value('DueDate', dt.datetime(2026, 12, 28, tzinfo=dt.timezone.utc)) == '2026-12-28'
    assert gate.exact_value('DueDate', '2026-12-28T00:00:00Z') == '2026-12-28'
    assert gate.exact_value('DueDate', '2026-12-28 12:34:00') == '2026-12-28 12:34:00'
    assert gate.exact_value('DueDate', '2026-12-28 invalid suffix') == '2026-12-28 invalid suffix'
    assert gate.exact_value('Plugin Output', ' 2026-12-28 x ') == ' 2026-12-28 x '
