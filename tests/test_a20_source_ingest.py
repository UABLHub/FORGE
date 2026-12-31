from pathlib import Path, PureWindowsPath
from test_rules import _load_generator

def test_recursive_ingest_exact_duplicate_and_logical_row_number(tmp_path):
    g = _load_generator()
    (tmp_path/'nested').mkdir()
    (tmp_path/'nested'/'deeper').mkdir()
    (tmp_path/'not_a_file.csv').mkdir()
    data = b'Plugin ID,Plugin Output\r\n1,"line 1\r\nline 2"\r\n2,other\r\n'
    (tmp_path/'a.csv').write_bytes(data)
    (tmp_path/'nested'/'copy.CSV').write_bytes(data)
    (tmp_path/'nested'/'a.csv').write_bytes(b'Plugin ID,Plugin Output\n3,new\n')
    (tmp_path/'nested'/'deeper'/'b.TXT').write_bytes(b'Plugin ID,Plugin Output\n4,deep\n')
    (tmp_path/'nested'/'~$ignore.csv').write_bytes(data)
    (tmp_path/'ignore.zip').write_bytes(data)
    rows, manifest = g.load_source_rows(tmp_path)
    assert [r['Plugin ID'] for r in rows] == ['1','2','3','4']
    assert [r['SourceRow'] for r in rows] == [2,3,2,2]
    assert rows[0]['Plugin Output'] == 'line 1\r\nline 2'
    assert rows[2]['SourcePath'] == str(tmp_path/'nested')
    assert sum(x['ImportStatus']=='SKIPPED_DUPLICATE_FILE' for x in manifest) == 1
    assert len(manifest) == 4

def test_ingest_empty_folder_and_m_contract(tmp_path):
    g = _load_generator()
    rows, manifest = g.load_source_rows(tmp_path)
    assert not rows and manifest[0]['ImportStatus']=='SKIPPED'
    queries = g.build_pq_queries(tmp_path)
    q = queries['qry_RawSource']
    assert 'Folder.Files(pInputFolder)' in q
    assert queries['pInputFolder'] == f'"{g.m_escape_path(tmp_path)}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'
    assert 'Excel.CurrentWorkbook' not in q and 'qry_Parameters' not in q
    assert 'Comparer.Ordinal(SortKey(a),SortKey(b))' in q
    assert 'each _[Len] = len and _[Bin] = bin' in q  # a21: length first, then exact bytes
    assert 'Binary.ToText(snapshot[Value], BinaryEncoding.Base64)' not in q  # a21: no Base64 copy
    assert 'Table.AddIndexColumn(withStatus, "SourceRow", 2, 1, Int64.Type)' in q
    assert 'then #table({"SourceFile","SourcePath","ImportStatus","SourceRow"}, {})' in q
    assert g.m_escape_path(PureWindowsPath(r'C:\ACAS\TestData')) == r'C:\ACAS\TestData'
