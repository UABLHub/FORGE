"""RC2 integration: every MatchStatus value F1 emits is counted by the right Executive Summary card (F3)."""
import fnmatch

from test_rules import _load_generator


def test_both_conflict_statuses_are_counted_and_others_are_not():
    g = _load_generator()
    src = open(g.__file__, encoding="utf-8").read()
    assert "ctx.count('tblManualState', [('MatchStatus', 'Conflict*')])" in src
    for s in (g.A27A_CONFLICT, g.A27A_CONFLICT_IDENTITY):
        assert fnmatch.fnmatch(s.lower(), 'conflict*'), s
    for s in (g.A27C_MATCH_ID_CHANGED, 'Matched', 'No longer detected', 'Refresh needed'):
        assert not fnmatch.fnmatch(s.lower(), 'conflict*'), s


def test_id_changed_string_is_identical_in_both_tracks():
    g = _load_generator()
    f1 = [v for k, v in vars(g).items() if k.startswith('A27A_') and isinstance(v, str) and 'ID changed' in v]
    assert f1 and all(v == g.A27C_MATCH_ID_CHANGED for v in f1), f1
