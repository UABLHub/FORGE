from pathlib import Path
from test_rules import _load_generator, comp

def test_negative_and_ambiguous_tokens_never_pass():
    g = _load_generator()
    for raw in ('NONCOMPLIANT','NON-COMPLIANT','NON COMPLIANT','NOT COMPLIANT','UNSATISFIED',
                'NOT SATISFIED','NOT PASSED','BYPASSED','PASSED BUT FAILED','PASSING','NON'):
        assert g.compliance_result_validation('Passed',raw) == 'CONFLICT'
    for raw in ('NONCOMPLIANT','NON-COMPLIANT','NOT COMPLIANT','UNSATISFIED','FAILED'):
        assert g.compliance_result_validation('Failed',raw) == 'PASS'
    for raw in ('PASS','PASSED','COMPLIANT','  satisfied  '):
        assert g.compliance_result_validation('Passed',raw) == 'PASS'
    assert g.compliance_result_validation('Passed','') == 'DERIVED_FROM_SEVERITY'
    assert g.compliance_result_validation('Manual','WARNING') == 'PASS'
    assert g.compliance_result_validation('Manual','REVIEWED') == 'CONFLICT'
    rows = g.normalize_rows([comp('900981','Low','NONCOMPLIANT'),
                             comp('900982','Low','COMPLIANT')], {}, {})
    assert rows[0]['ExpectedRoute'] == 'Compliance POAM'
    assert rows[0]['ResultValidation'] == 'CONFLICT'
    assert rows[1]['ExpectedRoute'] == 'Compliance Baseline'

def test_result_validation_m_contract():
    q = _load_generator().build_pq_queries(Path('inputs'))['fxA25NormalizeRows']
    line = next(x for x in q.splitlines() if '{"A25calc:resultAgrees", each' in x)
    assert 'Text.Contains' not in line
    assert 'List.Contains({"PASS","PASSED","SATISFIED","COMPLIANT"},[#"A25calc:rawResultUpper"])' in line
    assert 'List.Contains({"FAIL","FAILED","FAILURE","NONCOMPLIANT",' in line
