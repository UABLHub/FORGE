"""A19: match explicit compliance-result tokens/phrases, never substrings."""
from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

def sub(old,new,count=1):
    global s
    if s.count(old) != count:
        raise SystemExit(f"anchor count {s.count(old)} != {count}: {old[:100]!r}")
    s = s.replace(old,new)

# Complete allowed values, not substring matching (e.g. NONCOMPLIANT, UNSATISFIED).
allowed = {
    'Passed': ('PASS', 'PASSED', 'SATISFIED', 'COMPLIANT'),
    'Manual': ('MANUAL', 'WARN', 'WARNING', 'REVIEW', 'INFORMATIONAL'),
    'Failed': ('FAIL', 'FAILED', 'FAILURE', 'NONCOMPLIANT', 'NON-COMPLIANT', 'NON COMPLIANT',
               'NOT COMPLIANT', 'UNSATISFIED', 'NOT SATISFIED', 'OPEN', 'OPEN (NEW)'),
}
old = """    if compliance_result == 'Passed':
        agrees = any(k in raw_upper for k in ('PASS', 'SATISF', 'COMPLIANT'))
    elif compliance_result == 'Manual':
        agrees = any(k in raw_upper for k in ('MANUAL', 'WARN', 'REVIEW', 'INFORMATIONAL'))
    elif compliance_result == 'Failed':
        agrees = any(k in raw_upper for k in ('FAIL', 'NON', 'OPEN'))
    else:
        agrees = True"""
new = "    # Unknown severity stays reviewable; explicit unrecognized statuses conflict.\n"
new += "    allowed = " + repr(allowed) + "\n"
new += "    agrees = compliance_result not in allowed or raw_upper in allowed[compliance_result]"
sub(old,new)
old = 'resultAgrees = if complianceResult="Passed" then (rawResultUpper="" or Text.Contains(rawResultUpper,"PASS") or Text.Contains(rawResultUpper,"SATISF") or Text.Contains(rawResultUpper,"COMPLIANT")) else if complianceResult="Manual" then (rawResultUpper="" or Text.Contains(rawResultUpper,"MANUAL") or Text.Contains(rawResultUpper,"WARN") or Text.Contains(rawResultUpper,"REVIEW") or Text.Contains(rawResultUpper,"INFORMATIONAL")) else if complianceResult="Failed" then (rawResultUpper="" or Text.Contains(rawResultUpper,"FAIL") or Text.Contains(rawResultUpper,"NON") or Text.Contains(rawResultUpper,"OPEN")) else true,'
m = 'resultAgrees = ' + ' else '.join('if complianceResult="' + bucket + '" then List.Contains({' + ','.join('"' + t + '"' for t in tokens) + '},rawResultUpper)' for bucket,tokens in allowed.items()) + ' else true,'
sub(old,m)
versions = [v for v in ("A16", "A18") if f"VERSION = 'V25.1 LITE {v}'" in s]
if len(versions) != 1:
    raise SystemExit("expected A16 or A18")
v=versions[0]
sub(f"VERSION = 'V25.1 LITE {v}'", "VERSION = 'V25.1 LITE A19'")
sub(f"BUILD_NAME = 'FORGE Lite V25.1 {v} -", "BUILD_NAME = 'FORGE Lite V25.1 A19 -")
sub(f"DISPLAY_VERSION = 'V25.1 {v}'", "DISPLAY_VERSION = 'V25.1 A19'")
compile(s,str(p),'exec')
p.write_text(s,encoding='utf-8')
