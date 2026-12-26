"""Track A steps 3-4 plus the SLA decision, in both the Power Query and Python lanes.

- Info severity is a real ACAS tier below Low; for compliance it means Passed and
  routes to the Compliance Baseline (rc89 prod defect; rc91 fix ported).
- "CAT Source Value" becomes "Cross Reference" everywhere (user request; rc92).
- SLA days per the 2026-12-26 decision: Critical 21, High 21, Medium 45,
  Low 180, Info 180; compliance CAT I 30, II 90, III 180, Unknown CAT no date.
  Unknown vulnerability severity now gets no due date instead of an invented 90.
- "Due Soon" is 5 days or fewer (rulebook), not fewer than 5.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

def sub(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f"anchor count {n} != {count}: {old[:90]!r}")
    s = s.replace(old, new)

# Info -> Passed (M, active Normalized Source and any older copy that still carries it).
n = s.count('complianceResult = if sev="Low" then "Passed"')
if n < 1:
    raise SystemExit("M complianceResult anchor missing")
s = s.replace('complianceResult = if sev="Low" then "Passed"', 'complianceResult = if sev="Low" or sev="Info" then "Passed"')
# Info -> Passed (Python).
sub("def compliance_result_from_severity(sev: str) -> str:\n    if sev == 'Low':", "def compliance_result_from_severity(sev: str) -> str:\n    if sev in ('Low', 'Info'):")

# Cross Reference rename.
before = s.count("CAT Source Value")
s = s.replace("CAT Source Value", "Cross Reference")

# SLA (Python).
sub("days = {'Critical': 15, 'High': 30, 'Medium': 90, 'Low': 180, 'Info': 365}.get(severity, 90)\n    return d + dt.timedelta(days=days)",
    "days = {'Critical': 21, 'High': 21, 'Medium': 45, 'Low': 180, 'Info': 180}.get(severity)\n        if days is None:\n            return None\n    return d + dt.timedelta(days=days)")
sub("    if left < 5:\n        return 'Due Soon'", "    if left <= 5:\n        return 'Due Soon'")
# SLA (M).
sub(r'else (if sev = \"Critical\" then 15 else if sev = \"High\" then 30 else if sev = \"Medium\" then 90 else if sev = \"Low\" then 180 else if sev = \"Info\" then 365 else 90)'.replace('\\"', '"'),
    'else (if sev = "Critical" then 21 else if sev = "High" then 21 else if sev = "Medium" then 45 else if sev = "Low" then 180 else if sev = "Info" then 180 else null)')
sub('else if DaysLeft < 5 then "Due Soon"', 'else if DaysLeft <= 5 then "Due Soon"')

# Gate: lock the decisions in.
anchor = '    raw_q = q.get("qry_RawSource", "")\n'
sub(anchor,
    '    checks["info_compliance_is_passed"] = \'sev="Low" or sev="Info" then "Passed"\' in q.get("qry_NormalizedSource", "") and compliance_result_from_severity("Info") == "Passed"\n'
    '    checks["cross_reference_column_named"] = "Cross Reference" in comp_q and "CAT Source Value" not in "".join(q.values())\n'
    '    checks["sla_days_decision_2026_12_26"] = (\'if sev = "Critical" then 21 else if sev = "High" then 21 else if sev = "Medium" then 45 else if sev = "Low" then 180 else if sev = "Info" then 180 else null\' in q.get("fxSLADays", "")) and str(due_date("2026-01-01", "Medium")) == "2026-02-15" and due_date("2026-01-01", "Unknown") is None\n'
    + anchor)

s = s.replace("VERSION = 'V25.1 LITE A2'", "VERSION = 'V25.1 LITE A3'").replace("DISPLAY_VERSION = 'V25.1 A2'", "DISPLAY_VERSION = 'V25.1 A3'")
s = s.replace("BUILD_NAME = 'FORGE Lite V25.1 A2 - Track A steps 1-2 on rc87:", "BUILD_NAME = 'FORGE Lite V25.1 A3 - Track A steps 1-4 on rc87: Info compliance = Passed; CAT Source Value renamed Cross Reference; SLA 21/21/45/180 and CAT 30/90/180;")
p.write_text(s, encoding="utf-8")
print(f"a03 applied; Info anchors {n}; Cross Reference renames {before}")
