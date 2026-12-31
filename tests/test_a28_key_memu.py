from test_rules import _load_generator
from a28_key_memu import component, norm_output, digest, verify_anchors
import pytest

G=_load_generator()
Q=G.build_pq_queries("inputs")

@pytest.mark.parametrize("s", ["x"*498,"x"*499,"x"*500,"x"*4096,"x"*4097,
                           "😀"*2049,"ABC|POAM|DEF","~A28~Hthing","NOREF:literal",
                           "語"*40000+"A","語"*40000+"B"])
def test_full_evidence_component_matches_m_port(s):
    verify_anchors(Q)
    assert G.norm_output(s)==norm_output(s,G._A26B_WS)
    assert len(G.norm_output(s).encode("utf-16-le"))//2<=16390

def test_oversize_evidence_variant_is_full_digest_not_truncation():
    import base64,re
    row={"SourceFamily":"Vulnerability","Plugin ID":"123","Host (IP)":"host A","Plugin Output":"X"*40000+"A"}
    ev="EV1."+".".join(base64.b64encode(str(row.get(k,"")).encode()).decode() for k in
                      ("SourceFamily","Plugin ID","CVE","Control Reference","Host (IP)","Plugin Output"))
    assert Q["fxMakeEvidenceVariantKey"].index("full =")<Q["fxMakeEvidenceVariantKey"].index('"EV2." & fxA28Digest(full)')
    assert G.evidence_key(row)=="EV2."+digest(ev)
    assert G.evidence_key(dict(row,**{"Plugin Output":"X"*40000+"B"}))!=G.evidence_key(row)
