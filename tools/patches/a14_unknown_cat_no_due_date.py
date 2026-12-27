"""ChatGPT review (High): an Unknown-CAT compliance finding kept the DueDate from an earlier pass
that inferred a date. The final pass now always overwrites DueDate, blank when no SLA applies.
The M lane already returns null (fxDueDate), so this is a Python-lane fix."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
old = """        due = due_date(row.get('First Observed'), sev, row['SourceFamily'], row.get('CAT', ''))
        if due:
            row['DueDate'] = due.isoformat()
"""
new = """        due = due_date(row.get('First Observed'), sev, row['SourceFamily'], row.get('CAT', ''))
        row['DueDate'] = due.isoformat() if due else ''
"""
if s.count(old) != 1:
    raise SystemExit("anchor not found once")
s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
print("a14 applied")
