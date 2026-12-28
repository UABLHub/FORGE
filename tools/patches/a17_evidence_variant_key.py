"""A17: portable, unambiguous evidence identities; never truncate the encoding."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

def sub(old, new, count=1):
    global s
    if s.count(old) != count:
        raise SystemExit(f"anchor count {s.count(old)} != {count}: {old[:100]!r}")
    s = s.replace(old, new)

sub("import hashlib\nimport json", "import hashlib\nimport base64\nimport json")
sub("""    raw = '|'.join([row.get('SourceFamily', ''), row.get('Plugin ID', ''), row.get('CVE', ''), row.get('Control Reference', ''), row.get('Host (IP)', ''), norm_output(row.get('Plugin Output', ''))])
    return hashlib.sha1(raw.encode('utf-8', errors='ignore')).hexdigest()[:16]""",
    """    # Evidence identity is independent of the POAM's 500-character grouping key.
    # ASCII whitespace/case normalization is deterministic across Python/M cultures;
    # preserve all other Unicode characters and all normalized evidence content.
    output = re.sub(r'[ \\t\\r\\n\\v\\f]+', ' ', safe_text(row.get('Plugin Output'))).strip(' ')
    output = output.translate(str.maketrans('abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'))
    parts = [safe_text(row.get(k)) for k in ('SourceFamily', 'Plugin ID', 'CVE', 'Control Reference', 'Host (IP)')] + [output]
    return 'EV1.' + '.'.join(base64.b64encode(v.encode('utf-8')).decode('ascii') for v in parts)""")
sub(r"""(findingKey as any, hostIp as any, output as any) as text =>\nText.Start(Binary.ToText(Text.ToBinary(fxSafeText(findingKey) & fxSafeText(hostIp) & fxSafeText(output)), BinaryEncoding.Base64), 16)""",
    r"""(family as any, plugin as any, cve as any, control as any, hostIp as any, output as any) as text =>\nlet\n    space = " #(tab)#(cr)#(lf)" & Character.FromNumber(11) & Character.FromNumber(12),\n    clean = Text.Combine(List.Select(Text.SplitAny(fxSafeText(output), space), each _ <> ""), " "),\n    normalized = List.Accumulate({0..25}, clean, (state, i) => Text.Replace(state, Character.FromNumber(97+i), Character.FromNumber(65+i))),\n    parts = {fxSafeText(family), fxSafeText(plugin), fxSafeText(cve), fxSafeText(control), fxSafeText(hostIp), normalized},\n    encoded = List.Transform(parts, each Binary.ToText(Text.ToBinary(_, TextEncoding.Utf8, false), BinaryEncoding.Base64))\nin "EV1." & Text.Combine(encoded, ".")""")
sub("fxMakeEvidenceVariantKey(findKey, hostip, output)", "fxMakeEvidenceVariantKey(fam, plugin, cve, control, hostip, output)")
sub("fxMakeEvidenceVariantKey(findKey,hostip,output)", "fxMakeEvidenceVariantKey(family,plugin,cve,control,hostip,output)")
sub("VERSION = 'V25.1 LITE A16'", "VERSION = 'V25.1 LITE A17'")
sub("BUILD_NAME = 'FORGE Lite V25.1 A16 -", "BUILD_NAME = 'FORGE Lite V25.1 A17 -")
sub("DISPLAY_VERSION = 'V25.1 A16'", "DISPLAY_VERSION = 'V25.1 A17'")
compile(s, str(p), 'exec')
p.write_text(s, encoding="utf-8")
