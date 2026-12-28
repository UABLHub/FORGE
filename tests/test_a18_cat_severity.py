from pathlib import Path
from test_rules import _load_generator, comp, vuln

def test_cat_severity_never_infer_each_other():
    g = _load_generator()
    assert g.normalize_severity('', 'CAT I') == 'Unknown'
    assert g.normalize_severity('CAT II', 'CAT II') == 'Unknown'
    assert g.normalize_cat('', 'High') == 'Unknown'
    assert g.normalize_cat('CVE 123', 'Medium') == 'Unknown'
    assert g.extract_cat({'Severity': 'CAT II', 'Unrelated': 'CAT III'}) == ('Unknown', '', '')
    assert g.extract_cat({'Cross References': '[CAT|II]'}) == ('CAT II', 'Cross References', '[CAT|II]')
    assert g.extract_cat({'STIG Severity': 'III'}) == ('CAT III','STIG Severity','III')
    rows = g.normalize_rows([comp('900991', '', '', cat='I'),
                             comp('900992','High','FAILED',cat=''),
                             vuln('700991','High')], {}, {})
    assert rows[0]['Severity'] == 'Unknown' and rows[0]['CAT'] == 'CAT I'
    assert rows[0]['ExpectedRoute'] == 'Compliance POAM'
    assert rows[1]['CAT'] == 'Unknown' and rows[1]['DueDate'] == ''
    assert rows[2]['CAT'] == 'Unknown'
    assert rows[2]['Severity'] == 'High'

def test_cat_severity_m_contract():
    q = _load_generator().build_pq_queries(Path('inputs'))
    assert 'Text.Contains(c,' not in q['fxNormalizeSeverity']
    assert 'else if Sev' not in q['fxNormalizeCAT']
    assert 'FullRowFallback' not in q['fxExtractCAT']
    body = q['fxA25NormalizeRows']
    cat = next(line for line in body.splitlines() if '{"A25calc:catInfo", each CATFromValues' in line)
    assert '[#"A25raw:Severity"]' not in cat and '[#"A25calc:sev"]' not in cat
    assert '{"STIG Severity",[#"A25raw:STIG Severity"]}' in cat and '{"Cross References",[#"A25raw:Cross References"]}' in cat
    assert '{"A25calc:sev", each fxNormalizeSeverity([#"A25calc:sev0"])' in body
