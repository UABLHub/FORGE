#!/usr/bin/env python3
"""FORGE V25.1 LITE A27L3, exact patch against 42cccc5.
Usage: python tools/patches/a27l3_narrow_buffers.py [repo-root]
All LF-normalized SHA256s and unique anchors verified before any writes.
Tests and docs distributed alongside patch. Second run refused.
"""
import sys
import hashlib
from pathlib import Path

BASE_COMMIT = "42cccc5bec0080926df6cbe1ca898818d288820e"
PATCHES = {
    'src/forge_lite.py': (
        'e4783e647b4dc4b0e43d3c506a226d7b171fb44a3af92d03b3c7d7770d8fbe24',
        '868540075d8279cc8966890ac2a80dca5d942eb2ba8ccbb86cf080aca71870c7',
        (
            ("    except Exception:\n        pass\n    metrics['baseline_book'] = str(local_args.baseline_book)\n    return (xlsx, metrics)\nVERSION = 'V25.1 LITE A27L'\nBUILD_NAME = 'FORGE Lite V25.1 A27L - prod folder parameter, High orange, vulnerability Info retained in source; RC2: summary distinct counts written with Formula2; D9 Power Query health gate, advisory lane parity, CSV record-aware ingest; stable 8-char IDs, fail-closed Manual State, live summary; POAMRowKey whitespace matches Python; A25 withdrawn (13x slower natively); amber CF rule passes Operator; PQ host and evidence lists sorted like Python; build diagnostics copied to output; PQ field lookups raise no errors; connection-only diagnostic queries; Track A on rc87: dates formatted; POAM ID order and table shape match Power Query; R1C1 fallback colour rule; --static-only for tests; Python reference copy for Dev parity; macro-free _PROD.xlsx with privacy levels on; Unknown CAT gets no due date; scanner Result diagnostics (routing unchanged); safe Manual State key upgrade; explicit top-level release gate and baseline commit guard; colors as conditional formatting; Info compliance = Passed; raw Cross Reference separated from CAT Source Value; SLA 21/21/45/180 and CAT 30/90/180; Clear uses ClearContents on query-bound tables; downstream queries reference qry_NormalizedSource (RC8 topology) instead of reading tblNormalizedSource from the sheet; Normalized Source buffered per evaluation; named diagnostic signal scans (native A/B required)'\nPROFILE_NAME = 'FORGE Lite'\nDISPLAY_VERSION = 'V25.1 A27L'\nVISIBLE_SHEETS = ['Executive Summary', 'Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline', 'Needs Classification']  # a26b (D3): Needs Classification is visible\nHIDDEN_SHEETS = ['Executive Summary Source', 'Route Reconciliation', 'Baseline Seed', 'Vulnerability Repository', 'Manual State', 'Lite Config', 'Raw Source', 'Normalized Source', 'Color Matrix', 'Dropdown Selections']\nSHEET_ORDER = VISIBLE_SHEETS + HIDDEN_SHEETS\nLITE_OUTPUT_LOADS = {'qry_RawSource': ('Raw Source', 'tblRawSource'), 'qry_NeedsClassification': ('Needs Classification', 'tblNeedsClassification'), 'qry_VulnerabilityPOAM': ('Vulnerability POAM', 'tblVulnerabilityPOAM'), 'qry_CompliancePOAM': ('Compliance POAM', 'tblCompliancePOAM'), 'qry_ApplicationPOAM': ('Application POAM', 'tblApplicationPOAM'), 'qry_ComplianceBaseline': ('Compliance Baseline', 'tblComplianceBaseline')}\n",
             "    except Exception:\n        pass\n    metrics['baseline_book'] = str(local_args.baseline_book)\n    return (xlsx, metrics)\nVERSION = 'V25.1 LITE A27L3'\nBUILD_NAME = 'FORGE Lite V25.1 A27L3 - prod folder parameter, High orange, vulnerability Info retained in source; RC2: summary distinct counts written with Formula2; D9 Power Query health gate, advisory lane parity, CSV record-aware ingest; stable 8-char IDs, fail-closed Manual State, live summary; POAMRowKey whitespace matches Python; A25 withdrawn (13x slower natively); amber CF rule passes Operator; PQ host and evidence lists sorted like Python; build diagnostics copied to output; PQ field lookups raise no errors; connection-only diagnostic queries; Track A on rc87: dates formatted; POAM ID order and table shape match Power Query; R1C1 fallback colour rule; --static-only for tests; Python reference copy for Dev parity; macro-free _PROD.xlsx with privacy levels on; Unknown CAT gets no due date; scanner Result diagnostics (routing unchanged); safe Manual State key upgrade; explicit top-level release gate and baseline commit guard; colors as conditional formatting; Info compliance = Passed; raw Cross Reference separated from CAT Source Value; SLA 21/21/45/180 and CAT 30/90/180; Clear uses ClearContents on query-bound tables; downstream queries reference qry_NormalizedSource (RC8 topology) instead of reading tblNormalizedSource from the sheet; Normalized Source wide buffer removed for isolated experiment; named diagnostic signal scans (native A/B required)'\nPROFILE_NAME = 'FORGE Lite'\nDISPLAY_VERSION = 'V25.1 A27L3'\nVISIBLE_SHEETS = ['Executive Summary', 'Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline', 'Needs Classification']  # a26b (D3): Needs Classification is visible\nHIDDEN_SHEETS = ['Executive Summary Source', 'Route Reconciliation', 'Baseline Seed', 'Vulnerability Repository', 'Manual State', 'Lite Config', 'Raw Source', 'Normalized Source', 'Color Matrix', 'Dropdown Selections']\nSHEET_ORDER = VISIBLE_SHEETS + HIDDEN_SHEETS\nLITE_OUTPUT_LOADS = {'qry_RawSource': ('Raw Source', 'tblRawSource'), 'qry_NeedsClassification': ('Needs Classification', 'tblNeedsClassification'), 'qry_VulnerabilityPOAM': ('Vulnerability POAM', 'tblVulnerabilityPOAM'), 'qry_CompliancePOAM': ('Compliance POAM', 'tblCompliancePOAM'), 'qry_ApplicationPOAM': ('Application POAM', 'tblApplicationPOAM'), 'qry_ComplianceBaseline': ('Compliance Baseline', 'tblComplianceBaseline')}\n"),
            ("                  '    CueText = Text.Start(List.First(CueLineHits,CueText0),1200),', 'fxInferRemediation (A27L lines)')\n    return q\n\n\ndef build_pq_queries(input_dir: Path, baseline_book: Optional[Path]=None) -> Dict[str, str]:\n    q = _a27j_info_vulnerability(_a27j_raw_parameter(_a27b_patch_queries(dict(_a27b_prev_build_pq_queries(input_dir, baseline_book))), input_dir))\n    q = _a27l_signal_queries(_a27j_cve_queries(q))\n    defects = [f'{name}: {err}' for name, body in q.items() for err in _m_balance_errors(body)]\n    if defects:\n        raise RuntimeError('a27b: PQ static syntax gate failed: ' + ' | '.join(defects[:20]))\n    return q\n",
             "                  '    CueText = Text.Start(List.First(CueLineHits,CueText0),1200),', 'fxInferRemediation (A27L lines)')\n    return q\n\n\ndef _a27l3_narrow_buffer_queries(q: Dict[str, str]) -> Dict[str, str]:\n    # A27L3 EXPERIMENT ONLY: remove the all-row, evidence-bearing normalization\n    # buffer. Keep Make, Table.FromRecords, downstream filters and group-level\n    # Manual State/identity buffers unchanged as an independent native A/B.\n    n = q['qry_NormalizedSource']\n    q['qry_NormalizedSource'] = _a27b_sub(\n        n,\n        '    Normalized = Table.FromRecords(List.Transform(Records, each Make(_))),\\n'\n        '    Buffered = Table.Buffer(Normalized)\\nin Buffered',\n        '    Normalized = Table.FromRecords(List.Transform(Records, each Make(_)))\\nin Normalized',\n        'qry_NormalizedSource (A27L3 buffer-only experiment)',\n    )\n    return q\n\n\ndef build_pq_queries(input_dir: Path, baseline_book: Optional[Path]=None) -> Dict[str, str]:\n    q = _a27j_info_vulnerability(_a27j_raw_parameter(_a27b_patch_queries(dict(_a27b_prev_build_pq_queries(input_dir, baseline_book))), input_dir))\n    q = _a27l3_narrow_buffer_queries(_a27l_signal_queries(_a27j_cve_queries(q)))\n    defects = [f'{name}: {err}' for name, body in q.items() for err in _m_balance_errors(body)]\n    if defects:\n        raise RuntimeError('a27b: PQ static syntax gate failed: ' + ' | '.join(defects[:20]))\n    return q\n"),
        ),
    ),
}


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main():
    arg = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
    root = arg.parent.parent if arg.is_file() else arg
    pending = []
    try:
        for filename, (before, after, anchors) in PATCHES.items():
            target = root / filename
            original = target.read_text(encoding="utf-8")
            if digest(original) == after:
                raise ValueError(f"already applied: {filename}")
            if digest(original) != before:
                raise ValueError(f"{filename}: base hash differs; use exact 42cccc5 base")
            updated = original
            for i, (old, new) in enumerate(anchors, 1):
                if updated.count(old) != 1:
                    raise ValueError(f"{filename}: anchor {i} not present exactly once")
                updated = updated.replace(old, new, 1)
            if digest(updated) != after:
                raise ValueError(f"{filename}: result hash mismatch")
            pending.append((target, updated))
    except (OSError, ValueError) as exc:
        print(f"a27l3 refused: {exc}", file=sys.stderr)
        return 1
    for target, updated in pending:
        target.write_text(updated, encoding="utf-8", newline="\n")
    print("A27L3 applied: all anchors and hashes verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
