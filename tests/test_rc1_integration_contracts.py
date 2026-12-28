"""RC1 integration: column names one worker produces and another worker's formulas read must match."""
from test_rules import _load_generator


def test_exec_summary_reads_the_flags_column_w2_writes():
    g = _load_generator()
    col, pattern = g.ES_OPTIONAL_INPUTS['unclassified_flag']
    assert col == 'Flags' and col in g.VULN_HEADERS and col in g.APP_HEADERS
    assert pattern.startswith('*') and pattern.endswith('*')


def test_unclassified_python_row_is_counted_by_exec_summary_pattern():
    import fnmatch
    g = _load_generator()
    _, pattern = g.ES_OPTIONAL_INPUTS['unclassified_flag']
    for flag in ('Unclassified \u2013 no Plugin ID', 'Severity numeric fallback; Unclassified \u2013 no Plugin ID'):
        assert fnmatch.fnmatch(flag, pattern)


def test_exec_summary_reads_w3_closure_and_detection_columns():
    import fnmatch
    g = _load_generator()
    col = g.ES_OPTIONAL_INPUTS['closure_flag_column']
    assert col == 'ClosureCheck' and col in g.VULN_HEADERS and col in g.COMP_HEADERS
    lc = lambda s: s.lower()
    assert fnmatch.fnmatch(lc(g.A26C_CHECK_NOT_CONFIRMED), lc(g.ES_OPTIONAL_INPUTS['closure_not_confirmed']))
    assert fnmatch.fnmatch(lc(g.A26C_CHECK_REJECTED_PREFIX + 'missing ClosureDate'), lc(g.ES_OPTIONAL_INPUTS['closure_rejected']))
    pending_status = [s for s in g.STATUS_VALUES if 'pending verification' in s.lower()]
    assert pending_status and all(fnmatch.fnmatch(lc(s), lc(g.ES_OPTIONAL_INPUTS['closure_pending_status'])) for s in pending_status)
    mcol, mval = g.ES_OPTIONAL_INPUTS['manual_detection']
    assert mcol == 'MatchStatus' and mcol in g.A26C_MANUAL_FORMULA_HEADERS and mcol not in g.MANUAL_STATE_HEADERS and mval == g.A26C_NO_LONGER_DETECTED
