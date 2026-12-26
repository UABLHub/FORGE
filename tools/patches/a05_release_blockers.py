"""Track A step 8 (part): known gaps block a release instead of riding inside a PASS.

rc78-rc89 gate results carried text such as STATIC_ONLY_TEMPORARY while the
overall status was PASS. The gate now lists every such gap under
release_blockers and sets release_status NOT_RELEASABLE. The build still runs,
so Dev testing continues, but nothing with a blocker is called releasable.
"""
import sys
from pathlib import Path
p = Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
old = "    failed = [k for k,v in checks.items() if isinstance(v,bool) and not v]\n    if failed:\n        raise RuntimeError(\"FORGE Lite V25 clean-build integrity gate failed: \" + \", \".join(failed))\n    return checks\n"
if s.count(old) != 1: raise SystemExit("gate tail anchor missing")
new = ("    failed = [k for k,v in checks.items() if isinstance(v,bool) and not v]\n"
       "    if failed:\n        raise RuntimeError(\"FORGE Lite V25 clean-build integrity gate failed: \" + \", \".join(failed))\n"
       "    blockers = sorted(k for k, v in checks.items() if isinstance(v, str) and ('TEMPORARY' in v or 'disabled' in v.lower()))\n"
       "    checks[\"release_blockers\"] = blockers\n"
       "    checks[\"release_status\"] = \"NOT_RELEASABLE\" if blockers else \"RELEASABLE_PENDING_DEV_BOX_GATES\"\n"
       "    return checks\n")
s = s.replace(old, new)
s = s.replace("VERSION = 'V25.1 LITE A4'", "VERSION = 'V25.1 LITE A5'").replace("DISPLAY_VERSION = 'V25.1 A4'", "DISPLAY_VERSION = 'V25.1 A5'")
s = s.replace("BUILD_NAME = 'FORGE Lite V25.1 A4 - Track A steps 1-6 on rc87:", "BUILD_NAME = 'FORGE Lite V25.1 A5 - Track A on rc87: known gaps block release;")
p.write_text(s, encoding="utf-8"); print("a05 applied")
