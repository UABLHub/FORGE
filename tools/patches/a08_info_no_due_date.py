"""User decision 2026-12-26 15:06: Info severity gets no due date (both lanes)."""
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


sub("{'Critical': 21, 'High': 21, 'Medium': 45, 'Low': 180, 'Info': 180}.get(severity)",
    "{'Critical': 21, 'High': 21, 'Medium': 45, 'Low': 180}.get(severity)")
sub('else if sev = "Low" then 180 else if sev = "Info" then 180 else null', 'else if sev = "Low" then 180 else null', 2)
sub('and str(due_date("2026-01-01", "Medium")) == "2026-02-15"',
    'and str(due_date("2026-01-01", "Medium")) == "2026-02-15" and due_date("2026-01-01", "Info") is None')
p.write_text(s, encoding="utf-8")
print("a08 applied")
