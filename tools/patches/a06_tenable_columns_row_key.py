"""Track A step 5: real Tenable Security Center (ACAS) export columns, and the POAM row key.

Tenable Security Center names the per-host output column "Plugin Text" (the .nessus/Nessus CSV
call it "Plugin Output"). rc87-rc89 only knew "Plugin Output", so on a Security Center export the
row key fell back to Description, which is the same text for every host. Every host of a plugin
then landed on one POAM row (the 12-15 prod defect).

Rule after this patch (both lanes): a POAM row is Plugin/finding key + normalized per-host output,
exactly like a pivot table with Plugin ID and Plugin Output as row fields. Only real per-host output
columns can feed that key; Description, Synopsis and other plugin-level text never do.

Also:
- "STIG Severity" (Security Center column, values I / II / III) is a first-tier CAT source.
- fxNormOutput collapses runs of whitespace like the Python lane, so both lanes key identically.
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


def sub_all(old, new, minimum=1):
    global s
    n = s.count(old)
    if n < minimum:
        raise SystemExit(f"anchor count {n} < {minimum}: {old[:90]!r}")
    s = s.replace(old, new)
    return n


# 1. Output column aliases: add the Security Center name everywhere output is read (both lanes).
m_out = sub_all('"Plugin Output","Evidence"', '"Plugin Output","Plugin Text","Evidence"', 5)
py_out = sub_all("'Plugin Output', 'Evidence'", "'Plugin Output', 'Plugin Text', 'Evidence'", 4)

# 2. The row key never falls back to plugin-level text.
m_desc = sub_all('"Actual Value","Details","Description"}', '"Actual Value","Details"}', 2)
sub("'Actual Value', 'Details', 'Description')", "'Actual Value', 'Details')")

# 3. STIG Severity is a first-tier CAT source (both lanes).
m_cat = sub_all('Tier1 = {"CAT","CAT Level",', 'Tier1 = {"CAT","STIG Severity","CAT Level",', 3)
sub("_CAT_TIER1 = ('CAT', 'CAT Level',", "_CAT_TIER1 = ('CAT', 'STIG Severity', 'CAT Level',")

# 4. Output normalization parity: collapse whitespace in M as Python does.
# The generator stores M as Python string literals, so the newlines are the two characters backslash-n.
NL = "\\n"
sub("    clean = Text.Upper(Text.Trim(noCr))" + NL + "in" + NL + "    Text.Start(clean, 500)",
    '    noTab = Text.Replace(noCr, "#(tab)", " "),' + NL +
    '    clean = Text.Upper(Text.Combine(List.Select(Text.Split(noTab, " "), each _ <> ""), " "))' + NL + "in" + NL +
    "    Text.Start(clean, 500)")

# 5. Gates.
anchor = '    checks["sla_days_decision_2026_12_26"] = '
sub(anchor,
    '    checks["output_aliases_include_plugin_text"] = all(\'"Plugin Text"\' in q.get(k, "") for k in ("qry_NormalizedSource",))\n'
    '    checks["row_key_output_never_description"] = \'"Actual Value","Details","Description"}\' not in q.get("qry_NormalizedSource", "")\n'
    '    checks["cat_reads_stig_severity"] = \'"STIG Severity"\' in q.get("fxExtractCAT", "")\n'
    + anchor)

p.write_text(s, encoding="utf-8")
print(f"a06 applied: M output aliases {m_out}, Python output aliases {py_out}, M description fallbacks removed {m_desc}, M CAT tiers {m_cat}")
