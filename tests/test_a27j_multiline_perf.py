"""A27J: a linear M delimiter scanner and deterministic multiline fixture.
Python tests model the M iteration, not native Mashup timing.
"""
import csv
import importlib.util
import random
import re
from pathlib import Path

from test_rules import _load_generator

G = _load_generator()
RAW = G.build_pq_queries("inputs")["qry_RawSource"]
SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "make_multiline_perf_fixture.py"
spec = importlib.util.spec_from_file_location("perf_fixture", SCRIPT)
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


def emulated_generate(line, opened):
    # M UTF-16 unit indexing for non-BMP characters.
    b = line.encode("utf-16-le")
    units = "".join(chr(int.from_bytes(b[i:i+2],"little")) for i in range(0,len(b),2))
    events=[i for i,c in enumerate(units) if c in ',"']
    n=len(events)
    state=(0,opened,-1,None)
    bounds=[-1]
    while state[0]<n:
        i,q,skip,_=state
        p=events[i]
        if p==skip:
            next_state=(q,-1,None)
        elif units[p]==',':
            next_state=(q,-1,None if q else p)
        elif q:
            next_state=(True,p+1,None) if p+1<len(units) and units[p+1]=='"' else (False,-1,None)
        else:
            next_state=(p==0 or units[p-1]==',',-1,None)
        state=(i+1,*next_state)
        if state[3] is not None:
            bounds.append(state[3])
    bounds.append(len(units))
    def decode(s): return b"".join(ord(c).to_bytes(2,"little") for c in s).decode("utf-16-le")
    return state[1], [decode(units[a+1:b]) for a,b in zip(bounds,bounds[1:])]


def test_generated_m_scanner_does_not_append_per_event():
    body=RAW.split("A27eCsvLine = ",1)[1].split("A27eHeaderHits = ",1)[0]
    for fragment in ("List.Buffer(Text.PositionOfAny", "List.Generate(", "List.Buffer({s{0}+1} & next)",
                     "List.Last(states){1}", "List.RemoveNulls(List.Transform(states"):
        assert fragment in body
    assert "List.Accumulate" not in body and "s[Bounds]" not in body
    assert "List.Buffer(Lines.FromText(" in RAW
    assert "keep = List.Buffer(List.Select(records" in RAW


def test_m_scanner_matches_python_on_random_edge_and_long_physical_lines():
    rng=random.Random(2709)
    cases=['', 'abc', '"a,b","a""b",c', 'a,"line', 'last","x,y"', '😀,"a,😀"', '","' * 40000,
           '"'+('a,b,""'*30000)+'"']
    cases += [''.join(rng.choice('ab,\" 😀') for _ in range(rng.randrange(0,120))) for _ in range(1500)]
    for line in cases:
        for opened in (True,False):
            assert emulated_generate(line,opened)==G._a27e_csv_line(line,opened)


def test_small_multiline_workload_exact_rows_source_numbering_and_lengths(tmp_path):
    dest=tmp_path/"input"
    info=fixture.generate(dest,101,5)
    assert sum(p[1] for p in info)==101
    parsed,manifest=G.load_source_rows(dest)
    assert len(parsed)==101 and sum(m["Rows"] for m in manifest)==101
    assert [r["Plugin Text"] for r in parsed]==[fixture.fixture_row(i)[6] for i in range(101)]
    for row in parsed:
        assert 20<=len(row["Plugin Text"].splitlines())<=60
        assert all(row["Plugin Text"].splitlines())
        assert re.match(r"^(192\.0\.2|198\.51\.100|203\.0\.113)\.",row["IP Address"])
    assert all(m["HeaderLine"]==1 for m in manifest)
