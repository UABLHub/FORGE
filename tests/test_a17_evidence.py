import base64
from pathlib import Path
from test_rules import _load_generator

def test_evidence_variant_full_unambiguous_encoding():
    g = _load_generator()
    row = dict(zip(('SourceFamily', 'Plugin ID', 'CVE', 'Control Reference', 'Host (IP)', 'Plugin Output'),
                   ('Compliance', '123', '', 'AC-2', 'host (10.0.0.1)', 'a\t  b\n café')))
    key = g.evidence_key(row)
    assert key.startswith('EV1.')
    assert [base64.b64decode(p).decode() for p in key.split('.')[1:]] == [
        'Compliance', '123', '', 'AC-2', 'host (10.0.0.1)', 'A B CAFé']
    assert key == g.evidence_key(dict(row, **{'Plugin Output': 'A B CAFé'}))
    assert g.evidence_key(dict(row, **{'Plugin Output': 'x' * 600 + 'A'})) != g.evidence_key(dict(row, **{'Plugin Output': 'x' * 600 + 'B'}))
    assert key != g.evidence_key(dict(row, **{'Host (IP)': 'host (10.0.0.2)'}))
    assert g.evidence_key(dict(row, **{'Plugin ID': '1|2', 'CVE': '3'})) != g.evidence_key(dict(row, **{'Plugin ID': '1', 'CVE': '2|3'}))

def test_evidence_key_m_contract():
    g = _load_generator()
    q = g.build_pq_queries(Path('inputs'))
    key = q['fxMakeEvidenceVariantKey']
    assert 'Text.Start' not in key
    assert 'Text.ToBinary(_, TextEncoding.Utf8, false)' in key
    assert 'full = "EV1." & Text.Combine(encoded,".")' in key
    assert 'if Text.Length(full)<=32767 then full else "EV2." & fxA28Digest(full)' in key
    assert 'parts = {fxSafeText(family), fxSafeText(plugin), fxSafeText(cve), fxSafeText(control), fxSafeText(hostIp), normalized}' in key
    assert 'fxMakeEvidenceVariantKey(family,plugin,cve,control,hostip,output)' in q['qry_NormalizedSource']
