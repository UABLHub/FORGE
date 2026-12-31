"""a25g: M's POAMRowKey whitespace handling equals Python's (all 29 str.isspace characters)."""
import re
import sys

from test_rules import _load_generator


def test_m_whitespace_set_is_python_isspace():
    g = _load_generator()
    body = g.build_pq_queries("inputs", None)["fxNormOutput"]
    m_ws = {chr(int(h, 16)) for h in re.findall(r"#\(([0-9A-F]{4})\)", body)}
    py_ws = {chr(c) for c in range(sys.maxunicode + 1) if chr(c).isspace()}
    assert m_ws == py_ws
    assert "Text.SplitAny(t, ws)" in body


def test_emulated_m_matches_python_norm_output():
    g = _load_generator()
    body = g.build_pq_queries("inputs", None)["fxNormOutput"]
    ws = "".join(chr(int(h, 16)) for h in re.findall(r"#\(([0-9A-F]{4})\)", body))

    from a28_key_memu import norm_output, verify_anchors
    verify_anchors(g.build_pq_queries("inputs", None))

    def m(t):
        return norm_output(t, ws)

    for case in ["a\u00a0b", "  x\t\ty\r\nz ", "FALLBACK: \u201csmart quotes\u201d \u2014 non\u00a0breaking space",
                 "a\u3000b\u2028c\x85d\x1fe", "", "x" * 600]:
        assert m(case) == g.norm_output(case), repr(case)
