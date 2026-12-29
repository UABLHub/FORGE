"""a26a: the Power Query input-safety rules, ported to Python from the generated M text, equal the
Python lane on every case (decode, control characters, header line, ImportStatus, list and text caps).

The emulator reads its constants (control code points, header names, scan sizes, cell limit) out of
the M bodies, and works in UTF-16 code units as M Text functions do. Encoding decoders are Python's
codecs standing in for .NET's (UTF-8 and UTF-16 with replacement, Windows-1252 with 0x81/0x8D/0x8F/
0x90/0x9D passed through as U+0081 etc.): that equivalence is the one assumption the Dev box confirms.
"""
import csv
import re

import pytest

from test_rules import _load_generator


@pytest.fixture(scope="module")
def g():
    return _load_generator()


@pytest.fixture(scope="module")
def q(g):
    return g.build_pq_queries("inputs", None)


def u(s):
    """Python str -> M text (one char per UTF-16 code unit)."""
    b = s.encode("utf-16-le", "surrogatepass")
    return "".join(chr(int.from_bytes(b[i:i + 2], "little")) for i in range(0, len(b), 2))


def py(m):
    """M text -> Python str."""
    return b"".join(ord(c).to_bytes(2, "little") for c in m).decode("utf-16-le", "surrogatepass")


def m_constants(raw):
    ctrl_src = re.search(r"A26aCtrl = Text\.Combine\(List\.Transform\(\{([^}]*)\}", raw).group(1)
    ctrl = []
    for part in ctrl_src.split(","):
        a, _, b = part.strip().partition("..")
        ctrl += list(range(int(a), int(b or a) + 1))
    probe = re.findall(r'"([^"]*)"', re.search(r"A26aProbe = \{([^}]*)\}", raw).group(1))
    chars, lines = map(int, re.search(r'Text\.Split\(Text\.Start\(clean, (\d+)\), "#\(lf\)"\), (\d+)\)', raw).groups())
    return ctrl, probe, chars, lines


def m_decode(raw, data):
    """Port of A26aDecode (qry_RawSource), in M semantics. a27b: UTF-16 byte-pattern probe (a stray NUL is not UTF-16),
    Windows-1252 only when the UTF-8 decode replaced more U+FFFD than the file holds literal EF BF BD triples, the
    header is the line with the most header names (first on a tie), NOIDCOLUMN."""
    ctrl, probe, scan_chars, scan_lines = m_constants(raw)
    for frag in ("pairs = List.Min({32, Number.IntegerDivide(n, 2)})", "loZero * 4 >= pairs * 3", "not nulLE and hiZero * 4 >= pairs * 3",
                 "bad = replaced > literal", '"#(00EF)#(00BF)#(00BD)"', "idx = if found then List.PositionOf(hits, best) else 0",
                 'if found and idCols = 0 then "NOIDCOLUMN" else ""'):
        assert frag in raw, frag
    id_cells = re.findall(r'"([^"]*)"', re.search(r"A27bIdCells = \{([^}]*)\}", raw).group(1))
    ctrl_set = {chr(c) for c in ctrl}
    n = len(data)
    h = list(data[:min(64, n)])
    bom8 = n >= 3 and h[0] == 239 and h[1] == 187 and h[2] == 191
    le = n >= 2 and h[0] == 255 and h[1] == 254
    be = n >= 2 and h[0] == 254 and h[1] == 255
    pairs = min(32, n // 2)
    no_bom = not (bom8 or le or be)
    lo = sum(1 for i in range(pairs) if h[2 * i] != 0 and h[2 * i + 1] == 0) if no_bom else 0
    hi = sum(1 for i in range(pairs) if h[2 * i] == 0 and h[2 * i + 1] != 0) if no_bom else 0
    nul_le = no_bom and pairs > 0 and lo * 4 >= pairs * 3
    nul_be = no_bom and pairs > 0 and not nul_le and hi * 4 >= pairs * 3
    enc = 1200 if (le or nul_le) else 1201 if (be or nul_be) else 65001
    skip = 3 if bom8 else 2 if (le or be) else 0
    body = data[skip:]
    t8 = u(body.decode({1200: "utf-16-le", 1201: "utf-16-be", 65001: "utf-8"}[enc], errors="replace"))
    replaced = t8.count("\ufffd") if enc == 65001 else 0
    literal = u(body.decode("cp1252", errors="a26a_c1_passthrough")).count("\u00ef\u00bf\u00bd") if replaced else 0
    bad = replaced > literal
    t = u(body.decode("cp1252", errors="a26a_c1_passthrough")) if bad else t8
    has_ctrl = any(c in ctrl_set for c in t)                                    # Text.PositionOfAny >= 0
    clean = " ".join(re.split("[" + re.escape("".join(sorted(ctrl_set))) + "]", t)) if has_ctrl else t

    def cell(c):
        c1 = c.strip(" \t\r")                       # Text.Trim(c, {" ", tab, cr})
        c2 = c1.strip('"')                          # Text.Trim(c1, {""""})
        c3 = " ".join(x for x in re.split("[ \t]", c2) if x)
        return c3.upper() if all(" " <= ch <= "~" for ch in c3) else ""

    assert "A27eHeaderHits(lines)" in raw and "A27eCsvLine(line, s[InQuote])" in raw and "A27eCsvLine(lines{idx}, false)[Cells]" in raw
    # A27e: physical lines may be the middle of a quoted CSV record. Score only a record-start
    # line, using real CSV fields rather than splitting commas within a quoted field. csv.reader stands
    # in for M's CSV lexer; actual M source anchors are asserted in test_a27e_csv_ingest.
    def fields(line):
        return next(csv.reader([line]), [])

    def hits(line):
        return len([x for x in dict.fromkeys(cell(c) for c in fields(line)) if x in probe])

    lines = clean[:scan_chars].split("\n")[:scan_lines]
    starts = set()
    records = csv.reader((line + "\n" for line in lines))
    previous = 0
    for _record in records:
        starts.add(previous)
        previous = records.line_num
    hit = [hits(x) if i in starts else 0 for i, x in enumerate(lines)]
    best = max(hit) if hit else 0
    found = best >= 2
    idx = hit.index(best) if found else 0
    id_cols = len([x for x in dict.fromkeys(cell(c) for c in fields(lines[idx])) if x in id_cells]) if found else 0
    offset = 0 if idx == 0 else sum(len(x) + 1 for x in lines[:idx])
    tokens = [x for x in ("CP1252" if bad else "UTF16LE" if enc == 1200 else "UTF16BE" if enc == 1201 else "",
                          f"HEADERLINE{idx + 1}" if idx > 0 else "", "" if found else "NOHEADER",
                          "NOIDCOLUMN" if found and id_cols == 0 else "") if x]
    status = "Imported" if not tokens else "Imported_" + "_".join(tokens)
    return (clean if idx == 0 else clean[offset:]), status


def m_join_capped(values):
    """Port of fxJoinCapped (List.Generate), on M text."""
    full = "; ".join(values)
    n = len(values)
    if len(full) <= 32767:
        return full
    lens = [len(v) for v in values]
    marker = lambda k: "... (+" + str(n - k) + " more)"
    fits, state = [], {"k": 1, "L": lens[0]}
    while state["k"] <= n and state["L"] + 2 + len(marker(state["k"])) <= 32767:
        fits.append(state["k"])
        k = state["k"]
        state = {"k": k + 1, "L": state["L"] + 2 + (lens[k] if k < n else 0)}
    shown = fits[-1] if fits else 0
    return marker(0) if shown == 0 else "; ".join(values[:shown] + [marker(shown)])


def m_cap_text(t):
    """Port of fxCapText, on M text (a27b: the guard reads the UTF-16 bytes of units k0-1, k0: a valid pair only)."""
    n = len(t)
    if n <= 32767:
        return t
    k0 = 32767 - (24 + len(str(n)))
    pair = 0xD800 <= ord(t[k0 - 1]) <= 0xDBFF and 0xDC00 <= ord(t[k0]) <= 0xDFFF
    k = k0 - 1 if pair else k0
    return t[:k] + " ... (+" + str(n - k) + " more characters)"


HDR = "Plugin ID,Plugin Name,Severity,IP Address,Plugin Text\r\n"
ROW = '1,Name,High,192.0.2.1,"out, put"\r\n'
CASES = {
    "utf8": (HDR + ROW).encode("utf-8"),
    "utf8_bom": b"\xef\xbb\xbf" + (HDR + ROW).encode("utf-8"),
    "utf8_nonascii": (HDR + '2,N,High,192.0.2.2,"caf\u00e9 \u2014 \U0001f600 \u00a0"\r\n').encode("utf-8"),
    "utf8_literal_fffd": (HDR + "3,N,High,192.0.2.3,\ufffd\r\n").encode("utf-8"),
    "cp1252": (HDR + "4,N,High,192.0.2.4,caf\u00e9 \u201cq\u201d \u2013\r\n").encode("cp1252") + b"\x81\x9d",
    "utf16le_bom": b"\xff\xfe" + (HDR + ROW).encode("utf-16-le"),
    "utf16be_bom": b"\xfe\xff" + (HDR + ROW).encode("utf-16-be"),
    "utf16le_nobom": (HDR + ROW).encode("utf-16-le"),
    "utf16be_nobom": (HDR + ROW).encode("utf-16-be"),
    "utf16_odd_tail": b"\xff\xfe" + (HDR + ROW).encode("utf-16-le") + b"A",
    "preamble": ("Vulnerability Detail List\r\nGenerated: Dec 27, 2026\r\nRepository: ACAS\r\n" + HDR + ROW).encode("utf-8"),
    "preamble_astral": ("Report \U0001f600\U0001f600 title\r\n\r\n" + HDR + ROW).encode("utf-8"),
    "preamble_lf": "Title only\n".encode() + (HDR + ROW).replace("\r\n", "\n").encode(),
    "preamble_cp1252": ("Rapport g\u00e9n\u00e9r\u00e9\r\n" + HDR + ROW).encode("cp1252"),
    "quoted_padded_header": ('" Plugin  ID ",\t"Severity"\t,Other\r\n' + ROW).encode(),
    "no_header": b"Foo,Bar\r\n1,2\r\n",
    "header_after_30_lines": ("x\r\n" * 30 + HDR + ROW).encode(),
    "header_on_line_30": ("x\r\n" * 29 + HDR + ROW).encode(),
    "controls": (HDR + '5,N,High,192.0.2.5,"a\x00b\x1b[0m\x0bc\x0cd\x1fe\ufffef\uffffg\tTab\r\nnl"\r\n').encode("utf-8"),
    "controls_in_preamble": ("Title\x00\x1b\r\n" + HDR + ROW).encode("utf-8"),
    "non_ascii_header_cell": ("Plugin \u00cdD,Sev\u00e9rity\r\n" + ROW).encode("utf-8"),
    "empty": b"",
    "one_byte": b"P",
    "bom_only": b"\xef\xbb\xbf",
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_emulated_m_decode_matches_python(g, q, name):
    data = CASES[name]
    text, status = m_decode(q["qry_RawSource"], data)
    d = g.decode_source_bytes(data)
    assert py(text) == d["text"], name
    assert status == d["RowImportStatus"], name


def test_m_constants_are_the_python_constants(g, q):
    ctrl, probe, chars, lines = m_constants(q["qry_RawSource"])
    assert tuple(ctrl) == g.A26A_CONTROL_CODEPOINTS
    assert tuple(probe) == g.A26A_HEADER_PROBE
    assert (chars, lines) == (g.A26A_HEADER_SCAN_CHARS, g.A26A_HEADER_SCAN_LINES)
    illegal = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")  # openpyxl ILLEGAL_CHARACTERS_RE
    assert {chr(c) for c in range(0x20) if illegal.match(chr(c))} <= {chr(c) for c in ctrl}
    assert "32767" in q["fxJoinCapped"] and "32767" in q["fxCapText"] and g.XL_CELL_LIMIT == 32767


def test_rawsource_stays_firewall_safe_and_decides_per_file(q):
    raw = q["qry_RawSource"]
    # No other query referenced from the data-source query (fx functions would be references too).
    assert not re.search(r"(?<![A-Za-z0-9_])(fx[A-Z]\w*|qry_\w+)", raw)
    # Decided per file: the decode runs inside ParseOne, once per file, never inside a row `each`.
    assert raw.index("A26aDecode = (content as binary)") < raw.index("ParseOne =")
    assert "decoded = try A26aDecode(content)" in raw and "each importStatus" in raw
    assert "Csv.Document(prepared[Value][Text]" in raw and "Encoding=65001" not in raw


@pytest.mark.parametrize("values", [
    ["a", "b"],
    [f"host-{i:05d}.example.test (2001:db8::{i:x})" for i in range(1500)],
    [f"\U0001f600{i:05d}" for i in range(6000)],
    ["x" * 40000],
    ["x" * 32760, "y"],
    ["x" * 32767],
])
def test_emulated_m_join_capped_matches_python(g, values):
    assert py(m_join_capped([u(v) for v in values])) == g.join_capped(values)
    assert g._a26a_u16len(g.join_capped(values)) <= 32767


@pytest.mark.parametrize("text", ["short", "P" * 140000, "\U0001f600" * 20000, "a" + "\U0001f600" * 20000,
                                  "x" * 32767, "x" * 32768, "\u00e9" * 50000])
def test_emulated_m_cap_text_matches_python(g, text):
    assert py(m_cap_text(u(text))) == g.cap_text(text)


def test_m_caps_are_wired_where_python_caps(q):
    for name in ("fxHostIPJoin", "fxTextJoin"):
        assert q[name].count("fxJoinCapped(List.Sort(") == 1 and "Comparer.Ordinal))" in q[name]
    ns = q["qry_NormalizedSource"]
    assert '#"Plugin Output"=fxCapText(output), #"Plugin Output / Evidence"=fxCapText(output)' in ns
    # Keys still use the uncapped text, as in Python.
    assert 'fxNormOutput(output)' in ns and 'fxMakeEvidenceVariantKey(family,plugin,cve,control,hostip,output)' in ns
