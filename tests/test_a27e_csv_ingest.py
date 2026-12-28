"""A27E CSV regressions: only record-start headers, lossless reserved names, blank-line/NOROWS parity.

Run actual Python ingestion and independently model the generated M CSV recipe (not native Power Query).
The generated M anchors in the emulators prevent the model passing independently of the implementation.
"""
import csv
import io

import pytest

from test_rules import _load_generator
from test_a26a_emulated_m import m_decode, py
from test_a27b_parity_emulated_m import m_export_names

G = _load_generator()
RAW = G.build_pq_queries("inputs")["qry_RawSource"]

HEADER = "Plugin ID,Severity,IP Address,Plugin Output\r\n"
FAKE = "Plugin ID,Plugin Name,Severity,IP Address,Plugin Text,Host,Port,Protocol,CVE,Description"
REAL_EVIDENCE = 'Evidence with "quoted" words\r\n' + FAKE + '\r\n\r\nlast line'
MULTILINE = HEADER + '101,High,192.0.2.1,"' + REAL_EVIDENCE.replace('"', '""') + '"\r\n102,Medium,192.0.2.2,second\r\n'


def read_one(tmp_path, text):
    p = tmp_path / "scan.csv"
    p.write_bytes(text.encode("utf-8"))
    raw, manifest = G.load_source_rows(tmp_path)
    return raw, manifest[0]


@pytest.mark.parametrize("preamble,line", [("", 1), ("Report title\r\nGenerated report\r\n", 3)])
def test_header_probe_never_selects_line_inside_multiline_evidence(tmp_path, preamble, line):
    text = preamble + MULTILINE
    data = text.encode("utf-8")
    decoded = G.decode_source_bytes(data)
    mt, ms = m_decode(RAW, data)
    assert decoded["HeaderLine"] == line
    assert decoded["HeaderRecognized"] and decoded["IdColumnFound"]
    assert py(mt) == decoded["text"] == MULTILINE
    assert ms == decoded["RowImportStatus"]
    rows, meta = read_one(tmp_path, text)
    assert [r["Plugin ID"] for r in rows] == ["101", "102"]
    assert rows[0]["Plugin Output"] == REAL_EVIDENCE
    assert [r["SourceRow"] for r in rows] == [2, 3]
    assert meta["Rows"] == 2


def test_header_probe_does_not_count_probe_words_inside_single_quoted_field(tmp_path):
    # This preamble has many comma-separated keywords, but they are one CSV field, not header cells.
    fake = '"' + FAKE + '"\r\n'
    data = (fake + MULTILINE).encode()
    decoded = G.decode_source_bytes(data)
    mt, ms = m_decode(RAW, data)
    assert decoded["HeaderLine"] == 2 and decoded["HeaderRecognized"]
    assert py(mt) == decoded["text"] == MULTILINE and ms == decoded["RowImportStatus"]


def test_literal_unquoted_double_quote_is_not_multiline_opener(tmp_path):
    # A quote inside an unquoted preamble value is literal; it cannot suppress the real header.
    text = 'Report title with 12" display\r\n' + MULTILINE
    d = G.decode_source_bytes(text.encode())
    mt, ms = m_decode(RAW, text.encode())
    assert d["HeaderLine"] == 2 and py(mt) == d["text"] == MULTILINE and ms == d["RowImportStatus"]


def test_reserved_name_collision_keeps_every_export_value(tmp_path):
    names = ["SourceFile", "SourceFile (export)", "SourceFile (export)_1",
             "__x", "__x (export)", "ImportStatus", "ImportStatus (export)",
             "SourceRow", "SourceRow (export)", "Plugin ID", "Severity", "IP Address"]
    values = ["forged.csv", "literal export", "literal suffix", "internal one", "internal two",
              "ERROR", "status export", "999", "row export", "101", "High", "192.0.2.1"]
    dest = G.a27e_export_names(names)
    assert dest == m_export_names(names)
    assert len(dest) == len(set(dest)) == len(names)
    assert dest[names.index("SourceFile")] == "SourceFile (export)_2"
    # Non-reserved spellings already in the export must not be renamed to make room.
    for name in ("SourceFile (export)", "SourceFile (export)_1", "ImportStatus (export)", "SourceRow (export)"):
        assert dest[names.index(name)] == name
    out = io.StringIO(newline="")
    w = csv.writer(out, lineterminator="\r\n")
    w.writerow(names)
    w.writerow(values)
    rows, _ = read_one(tmp_path, out.getvalue())
    assert len(rows) == 1
    r = rows[0]
    assert {n: r[n] for n in dest} == dict(zip(dest, values))
    assert (r["SourceFile"], r["ImportStatus"], r["SourceRow"]) == ("scan.csv", "Imported", 2)
    assert G.normalize_rows(rows, {}, {})[0]["ExpectedRoute"] == "Vulnerability POAM"


def test_blank_lines_do_not_inflate_source_rows_but_multiline_and_explicit_empty_fields_stay(tmp_path):
    text = HEADER + '\r\n101,High,192.0.2.1,"a\r\n\r\nb"\r\n\r\n,,,\r\n\r\n"",,,\r\n102,Low,192.0.2.2,x\r\n\r\n'
    rows, meta = read_one(tmp_path, text)
    assert len(rows) == meta["Rows"] == 4
    assert [r["SourceRow"] for r in rows] == [2, 3, 4, 5]
    assert rows[0]["Plugin Output"] == "a\r\n\r\nb"
    assert rows[1]["Plugin ID"] == rows[2]["Plugin ID"] == ""
    assert rows[3]["Plugin ID"] == "102"
    assert all(r["ImportStatus"] == "Imported" for r in rows)


@pytest.mark.parametrize("blank", ["", "\r\n\r\n", "\n\n\n"])
def test_header_with_only_blank_lines_emits_one_norows_placeholder(tmp_path, blank):
    rows, meta = read_one(tmp_path, HEADER + blank)
    assert len(rows) == 1 and meta["Rows"] == 0
    assert {k: rows[0][k] for k in ("SourceRow", "ImportStatus", "ImportError")} == {
        "SourceRow": 1, "ImportStatus": "Imported_NOROWS", "ImportError": "No data rows"
    }


def test_m_blank_record_filter_uses_quote_aware_lines_and_not_generic_empty_cells():
    # Native QuoteStyle.Csv behavior itself requires Excel. The M recipe must use logical records
    # including line endings, filtering only the four literal blank-record forms.
    assert 'Lines.FromText(t, [QuoteStyle=QuoteStyle.Csv, CsvStyle=CsvStyle.QuoteAfterDelimiter, Delimiter=",", IncludeLineSeparators=true])' in RAW
    assert '"", "#(lf)", "#(cr)", "#(cr)#(lf)"' in RAW


def m_blank_filter(text):
    """Model Lines.FromText(..., IncludeLineSeparators=true) for these LF/CRLF fixtures.
    csv.reader reports physical line counts for each record; reconstruct exact spans and
    filter the M literal set, not records that are parsed as empty fields.
    """
    assert "A27eStripBlankRecords" in RAW
    assert 'not List.Contains({"", "#(lf)", "#(cr)", "#(cr)#(lf)"}, _)' in RAW
    assert 'Text.Combine(keep, "")' in RAW
    lines = text.splitlines(keepends=True)
    keep = []
    start = 0
    reader = csv.reader(io.StringIO(text, newline=""))
    for _record in reader:
        record = "".join(lines[start:reader.line_num])
        if record not in ("", "\n", "\r", "\r\n"):
            keep.append(record)
        start = reader.line_num
    return "".join(keep)


@pytest.mark.parametrize("text", [
    HEADER + "\r\n\r\n",
    HEADER + '\r\n101,High,192.0.2.1,"a\r\n\r\nb"\r\n\r\n,,,\r\n\r\n"",,,\r\n\r\n',
])
def test_blank_record_model_agrees_with_python_ingestion(tmp_path, text):
    rows, meta = read_one(tmp_path, text)
    filtered = m_blank_filter(text)
    header, *records = list(csv.reader(io.StringIO(filtered, newline="")))
    assert header == HEADER.strip().split(",")
    assert meta["Rows"] == len(records)
    if records:
        assert [tuple(r[h] for h in header) for r in rows] == [tuple(rec) for rec in records]
        assert [r["SourceRow"] for r in rows] == list(range(2, len(records) + 2))
    else:
        assert len(rows) == 1 and rows[0]["SourceRow"] == 1 and rows[0]["ImportStatus"].endswith("_NOROWS")
        assert 'importStatusOut = if not noRows then importStatus else if importStatus = "Imported" then "Imported_NOROWS"' in RAW
        assert 'in if noRows then placeholder else withSourceRow' in RAW
