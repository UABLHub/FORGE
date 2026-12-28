"""Dates from real Security Center exports (product-logic swarm finding, CRITICAL, verified).

Tenable Security Center writes First Discovered as 'Jan 1, 2026 08:00:00 EST'. Python's
parse_date returned None for it, and the M lane used a culture-dependent Date.FromText that very
likely failed on the time and zone. Every row then got 'No Due Date', Critical and CAT I included.
The synthetic mirror corpus uses ISO dates, so parity never exercised this.

Both lanes now use the same explicit, culture-independent parser on the first date token:
  1. ISO        2026-01-01 / 2026/01/01 (a time after it is ignored)
  2. US slash   1/2/2026, 01/02/26 (month first; a two-digit year means 20yy)
  3. Named      Jan 1, 2026 08:00:00 EST / January 1 2026 (Security Center, Nessus)
  4. Day-month  01-Jan-2026
anything else gives no date. A native date or datetime value is used as is.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new):
    global s
    if s.count(old) != 1:
        raise SystemExit(f"anchor count {s.count(old)} != 1: {old[:80]!r}")
    s = s.replace(old, new)


sub("""    s = safe_text(v)
    if not s:
        return None
    for fmt in ('%Y-%m-%d', '%m/%d/%Y', '%m/%d/%y', '%Y/%m/%d', '%d-%b-%Y'):
        try:
            return dt.datetime.strptime(s[:11], fmt).date()
        except Exception:
            pass
    try:
        return dt.date.fromisoformat(s[:10])
    except Exception:
        return None
""", """    s = safe_text(v).strip()
    if not s:
        return None
    months = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
    tok = [t for t in re.split(r'[ \\t]+', s.replace(',', ' ')) if t]
    first = tok[0] if tok else ''

    def num(x: str) -> Optional[int]:
        try:
            return int(x)
        except Exception:
            return None

    def mk(y: Optional[int], m: Optional[int], d: Optional[int]) -> Optional[dt.date]:
        if y is None or m is None or d is None:
            return None
        try:
            return dt.date(y, m, d)
        except Exception:
            return None

    if len(first) >= 10 and first[4] in '-/':
        iso = mk(num(first[:4]), num(first[5:7]), num(first[8:10]))
        if iso:
            return iso
    parts = first.split('/')
    if len(parts) == 3 and len(parts[2]) >= 2:
        y = num(parts[2])
        y = 2000 + y if y is not None and y < 100 else y
        slash = mk(y, num(parts[0]), num(parts[1]))
        if slash:
            return slash
    if len(first) >= 3 and first[:3].upper() in months and len(tok) >= 3:
        named = mk(num(tok[2]), months.index(first[:3].upper()) + 1, num(tok[1]))
        if named:
            return named
    parts = first.split('-')
    if len(parts) == 3 and len(parts[1]) >= 3 and parts[1][:3].upper() in months:
        return mk(num(parts[2]), months.index(parts[1][:3].upper()) + 1, num(parts[0]))
    return None
""")

NL = "\\n"
old_m = ("q['fxParseDate'] = '(value as any) as nullable date =>" + NL + "let" + NL +
         "    t = fxSafeText(value)," + NL +
         "    d = try Date.From(value) otherwise try Date.FromText(t) otherwise null" + NL +
         "in" + NL + "    d'")
m_lines = [
    "(value as any) as nullable date =>",
    "let",
    "    direct = if Value.Is(value, type date) then value else if Value.Is(value, type datetime) or Value.Is(value, type datetimezone) then Date.From(value) else null,",
    "    t0 = Text.Trim(fxSafeText(value)),",
    "    months = {\"JAN\",\"FEB\",\"MAR\",\"APR\",\"MAY\",\"JUN\",\"JUL\",\"AUG\",\"SEP\",\"OCT\",\"NOV\",\"DEC\"},",
    "    tok = List.Select(Text.SplitAny(Text.Replace(t0, \",\", \" \"), \" #(tab)\"), each _ <> \"\"),",
    "    first = if List.Count(tok) > 0 then tok{0} else \"\",",
    "    num = (x as text) as nullable number => try Int64.From(Number.FromText(x, \"en-US\")) otherwise null,",
    "    mk = (y as nullable number, m as nullable number, d as nullable number) as nullable date => if y = null or m = null or d = null then null else try #date(y, m, d) otherwise null,",
    "    iso = if Text.Length(first) >= 10 and (Text.Middle(first, 4, 1) = \"-\" or Text.Middle(first, 4, 1) = \"/\") then mk(num(Text.Start(first, 4)), num(Text.Middle(first, 5, 2)), num(Text.Middle(first, 8, 2))) else null,",
    "    sp = Text.Split(first, \"/\"),",
    "    sy = if List.Count(sp) = 3 and Text.Length(sp{2}) >= 2 then num(sp{2}) else null,",
    "    slash = if sy = null then null else mk(if sy < 100 then 2000 + sy else sy, num(sp{0}), num(sp{1})),",
    "    mi = if Text.Length(first) >= 3 then List.PositionOf(months, Text.Upper(Text.Start(first, 3))) else -1,",
    "    named = if mi >= 0 and List.Count(tok) >= 3 then mk(num(tok{2}), mi + 1, num(tok{1})) else null,",
    "    dp = Text.Split(first, \"-\"),",
    "    dmi = if List.Count(dp) = 3 and Text.Length(dp{1}) >= 3 then List.PositionOf(months, Text.Upper(Text.Start(dp{1}, 3))) else -1,",
    "    dmy = if dmi >= 0 then mk(num(dp{2}), dmi + 1, num(dp{0})) else null,",
    "    d = if direct <> null then direct else if iso <> null then iso else if slash <> null then slash else if named <> null then named else dmy",
    "in",
    "    d",
]
new_m = "q['fxParseDate'] = " + repr("\n".join(m_lines))
sub(old_m, new_m)
s = s.replace("VERSION = 'V25.1 LITE A24'", "VERSION = 'V25.1 LITE A24B'").replace("DISPLAY_VERSION = 'V25.1 A24'", "DISPLAY_VERSION = 'V25.1 A24B'")
p.write_text(s, encoding="utf-8")
print("a24b applied")
