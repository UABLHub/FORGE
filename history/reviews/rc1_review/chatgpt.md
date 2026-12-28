# ChatGPT review of RC1 (84de359), 2026-12-28 11:36–12:10 ET — summary by Claude

ChatGPT used its own orchestrator-worker review (M performance, Python–M parity, adversarial lifecycle,
an orchestrator, and an independent verifier who reproduced the critical findings). It re-ran 291/291
tests and the mirror (10923/560/123/97, six loads) on the GitHub commit. It made no code changes.

**Disposition: HOLD — RC1 should remain an integration candidate, not the next Dev-box candidate.**
"Do not discard RC1. Hold it and harden it." Lifecycle integrity is the most consequential risk.

BLOCKERS
- B01 Short IDs can be reused across months (reproduced with plugins 701234 and 19506); IDs grow and shrink as collisions come and go.
- B02 A title update can swap two IDs: suffixes are assigned by POAMRowKey rank, so remediation records move between findings. A conflicting POAM ID and POAMRowKey silently pick the ID.
- B03 Closure verification: a rejected closure is "Closure verified" after a passing scan; a title or host change loses the evidence. Separate scanner state, closure validity, verification and identity continuity.
- B04 MatchStatus and the Python diagnostic report a reattachment the real resolver didn't apply (ambiguous or competing rows).
- B05 Duplicate canonical headers: M resolves precedence after combining files, Python per file → different findings.
- B06 D3 incomplete: unclassified Medium/Low/Info routed as Informational/Source Pivot Only, not Needs Classification.
- B07 The gate passes when Input Safety, Manual State or CF sections are missing (132/132 PASS); NC and Raw only checked by counts.

MAJOR (M01–M12): ID rows falling back to unrelated FindingKey+host history; the Baseline overwriting the COMP ID
with BASE00001; ASCII-only upper-casing splitting café/CAFÉ in old keys; Reopened depending on unpersisted
history; header alias gaps (LAST OBSERVED, lowercase endpoint/line); long evidence lost or over the cell
limit; reserved metadata headers breaking M import; encoding detection mis-handling U+FFFD and stray NULs;
UTF-16 vs code-point ordering; the gate rejecting valid zero-compliance output; MatchStatus snapshot before
recalc; Executive Summary distinct counts wrong under COUNTIF wildcard semantics (1.5 distinct, #DIV/0!).
Also: T3 doesn't prove Refresh All refreshed (cached values); Python-expected Excel errors compare equal;
artifact provenance (version still A25G); the Dev companion is replaced before the workflow gate passes.

Performance: RC1 is not A25E; no wide chain, buffers intact, joins not per-row lookups. Risks listed:
Raw Source decoding, per-row control/provenance tokenization, Normalized re-evaluation, ID assignment,
Manual State joins and formulas at prod scale, volatile distinct counts.

Recommended order: identity → Manual State conflicts and migration accounting → closure lifecycle → input/
header/routing parity → evidence and summary correctness → fail-closed gate → fresh review → native qualification.
Proposed a fixture list (cross-month collision, title swap, conflicting IDs, ambiguous Manual State, split/
merge, pass/fail/pass, rejected-then-passing, reversed duplicate headers, case-variant headers, D3 matrix,
long text, reserved headers, U+FFFD, wildcard IDs, zero compliance, missing gate sections).
