"""Independent port of the A28 M text/key functions, not a native engine.
Every caller validates formula anchors. Uses UTF-16 code units, UTF-8 Base64,
and decimal modular arithmetic per fxA28Digest rather than generator helpers.
"""
import base64
import re

def digest(value):
    b = value.encode("utf-16-le", errors="surrogatepass")
    hashes = []
    for factor, prime in [(8191,1099511627689),(8179,1099511627609),(8167,1099511627581)]:
        n = 0
        for v in b:
            n = (n*factor + v) % prime
        hashes.append("".join("0123456789ABCDEF"[(n//(16**i))%16] for i in range(9,-1,-1)))
    return str(len(b)) + ":" + "".join(hashes)

def component(value, limit=1024, evidence=False):
    value = str(value or "").strip()
    units = len(value.encode("utf-16-le", errors="surrogatepass"))//2
    if units > limit:
        return "~A28~H" + digest(value)
    if "|" in value or value.startswith(("~A28~","NOREF:")) or (evidence and units>=498):
        return "~A28~B"+base64.b64encode(value.encode("utf-8")).decode("ascii")
    return value

def norm_output(value, whitespace):
    t = str(value or "").strip()
    t = " ".join(p for p in re.split("["+re.escape(whitespace)+"]", t) if p)
    return component("".join(chr(ord(c)-32) if "a"<=c<="z" else c for c in t), 4096, True)

def verify_anchors(q):
    assert "fxA28Component(fxAsciiUpper(collapsed),4096,true)" in q["fxNormOutput"]
    for token in ('n > limit','fxA28Digest(t)','TextEncoding.Utf8','n >= 498','"NOREF:"'):
        assert token in q["fxA28Component"]
    for token in ('1099511627689,1099511627609,1099511627581','8191,8179,8167',
                  'TextEncoding.Unicode','List.Buffer','Number.Mod(a * bases{i} + b, mods{i})',
                  'Number.IntegerDivide(h, Number.Power(16,j))'):
        assert token in q["fxA28Digest"]
