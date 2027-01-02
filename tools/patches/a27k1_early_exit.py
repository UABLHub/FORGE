#!/usr/bin/env python3
"""FORGE V25.1 LITE A27K1, exact patch against 4d08f95.
Usage: python tools/patches/a27k1_early_exit.py [repo-root]
All LF-normalized SHA256s and unique anchors verified before any writes.
Tests and docs distributed alongside patch. Second run refused.
"""
import sys
import hashlib
from pathlib import Path

BASE_COMMIT = "4d08f950d7ecb8243f8be52580cd150ab2528b60"
PATCHES = {
    'src/forge_lite.py': (
        'ac256f65cafaba024a03c8f0487fa181006d26f98c54a982971654eb190721cd',
        'f833f477adc1dec33d60f9df73436c50f411cd5db65755d545b893d5cc4c5df5',
        (
            ('    # Existing wide buffer retained, new buffers are row ID + a pair key only, never evidence.\n    n = _a27b_sub(n,\'    Buffered = Table.Buffer(Normalized)\\nin Buffered\',\n        \'    Buffered = Table.Buffer(Normalized),\\n\'\n        \'    // A27K: NEEDS NATIVE A/B. Keep the existing per-evaluation buffer; join only narrow CVE/IP keys.\\n\'\n        \'    Indexed = Table.AddIndexColumn(Buffered,"_A27KRow",0,1,Int64.Type),\\n\'\n        \'    Slim = Table.SelectColumns(Indexed,{"_A27KRow","_A27KInspectorType","_A27KACAS","ExpectedRoute","Status","Severity","CVE","CVE Source","IP"},MissingField.UseNull),\\n\'\n        \'    EC2 = Table.SelectRows(Slim, each [_A27KInspectorType]="AWS_EC2_INSTANCE" and [ExpectedRoute]="Vulnerability POAM" and [Status]<>"Closed" and [#"CVE Source"]="Scanner"),\\n\'\n        \'    CandidateLists = Table.AddColumn(Table.SelectColumns(EC2,{"_A27KRow","CVE","IP"}),"_Pair",each fxA27KPairs([CVE],[IP]),type list),\\n\'\n        \'    PairRows = Table.Buffer(Table.SelectColumns(Table.ExpandListColumn(Table.SelectRows(CandidateLists,each not List.IsEmpty([_Pair])),"_Pair"),{"_A27KRow","_Pair"})),\\n\'\n        \'    Covered0 = if Table.IsEmpty(PairRows) then #table({"_A27KRow"},{}) else\\n\'\n        \'        let\\n\'\n        \'            Active = Table.SelectRows(Slim,each [_A27KACAS]=true and [ExpectedRoute]="Vulnerability POAM" and [Status]<>"Closed" and List.Contains({"Critical","High","Medium","Low"},[Severity]) and [#"CVE Source"]="Scanner"),\\n\'\n        \'            AcasLists = Table.AddColumn(Table.SelectColumns(Active,{"CVE","IP"}),"_Pair",each fxA27KPairs([CVE],[IP]),type list),\\n\'\n        \'            AcasPairs = Table.Buffer(Table.Distinct(Table.SelectColumns(Table.ExpandListColumn(Table.SelectRows(AcasLists,each not List.IsEmpty([_Pair])),"_Pair"),{"_Pair"}))),\\n\'\n        \'            Missing = Table.Distinct(Table.SelectColumns(Table.NestedJoin(PairRows,{"_Pair"},AcasPairs,{"_Pair"},"_Miss",JoinKind.LeftAnti),{"_A27KRow"})),\\n\'\n        \'            AllIds = Table.Distinct(Table.SelectColumns(PairRows,{"_A27KRow"}))\\n\'\n        \'        in Table.SelectColumns(Table.NestedJoin(AllIds,{"_A27KRow"},Missing,{"_A27KRow"},"_Uncovered",JoinKind.LeftAnti),{"_A27KRow"}),\\n\'\n        \'    Covered = Table.Buffer(Covered0),\\n\'\n        \'    Result = if Table.IsEmpty(Covered) then Buffered else\\n\'\n        \'        let\\n\'\n        \'            Joined = Table.NestedJoin(Indexed,{"_A27KRow"},Covered,{"_A27KRow"},"_Covered",JoinKind.LeftOuter),\\n\'\n        \'            Routed = Table.AddColumn(Joined,"_ExpectedRoute",each if Table.IsEmpty([_Covered]) then [ExpectedRoute] else "Source Pivot Only",type text),\\n\'\n        \'            Reason = Table.AddColumn(Routed,"_RouteReason",each if Table.IsEmpty([_Covered]) then [RouteReason] else if [Status]="Suppressed" then "Covered by ACAS; suppressed in AWS Inspector" else "Covered by ACAS",type text),\\n\'\n        \'            StatusRoute = Table.AddColumn(Reason,"_RouteStatus",each if Table.IsEmpty([_Covered]) then [RouteStatus] else "Covered by ACAS",type text),\\n\'\n        \'            Removed = Table.RemoveColumns(StatusRoute,{"_A27KRow","_Covered","ExpectedRoute","RouteReason","RouteStatus"})\\n\'\n        \'        in Table.RenameColumns(Removed,{{"_ExpectedRoute","ExpectedRoute"},{"_RouteReason","RouteReason"},{"_RouteStatus","RouteStatus"}}),\\n\'\n        \'    Output = Table.RemoveColumns(Result,{"_A27KInspectorType","_A27KACAS"},MissingField.Ignore)\\n\'\n        \'in Output\', w)\n    q[\'qry_NormalizedSource\'] = n\n    return q\n',
             '    # Existing wide buffer retained, new buffers are row ID + a pair key only, never evidence.\n    n = _a27b_sub(n,\'    Buffered = Table.Buffer(Normalized)\\nin Buffered\',\n        \'    Buffered = Table.Buffer(Normalized),\\n\'\n        \'    // A27K: NEEDS NATIVE A/B. Keep the existing per-evaluation buffer; join only narrow CVE/IP keys.\\n\'\n        \'    // A27K1: scan just the candidate discriminator columns before indexing or expanding pairs.\\n\'\n        \'    IsEligibleEC2 = each [_A27KInspectorType]="AWS_EC2_INSTANCE" and [ExpectedRoute]="Vulnerability POAM" and [Status]<>"Closed" and [#"CVE Source"]="Scanner",\\n\'\n        \'    EC2 = Table.SelectRows(Table.SelectColumns(Buffered,{"_A27KInspectorType","ExpectedRoute","Status","CVE Source"},MissingField.UseNull),IsEligibleEC2),\\n\'\n        \'    Result = if Table.IsEmpty(EC2) then Buffered else\\n\'\n        \'        let\\n\'\n        \'            Indexed = Table.AddIndexColumn(Buffered,"_A27KRow",0,1,Int64.Type),\\n\'\n        \'            Slim = Table.SelectColumns(Indexed,{"_A27KRow","_A27KInspectorType","_A27KACAS","ExpectedRoute","Status","Severity","CVE","CVE Source","IP"},MissingField.UseNull),\\n\'\n        \'            Candidates = Table.SelectRows(Slim,IsEligibleEC2),\\n\'\n        \'            CandidateLists = Table.AddColumn(Table.SelectColumns(Candidates,{"_A27KRow","CVE","IP"}),"_Pair",each fxA27KPairs([CVE],[IP]),type list),\\n\'\n        \'            PairRows = Table.Buffer(Table.SelectColumns(Table.ExpandListColumn(Table.SelectRows(CandidateLists,each not List.IsEmpty([_Pair])),"_Pair"),{"_A27KRow","_Pair"})),\\n\'\n        \'            Covered0 = if Table.IsEmpty(PairRows) then #table({"_A27KRow"},{}) else\\n\'\n        \'                let\\n\'\n        \'                    Active = Table.SelectRows(Slim,each [_A27KACAS]=true and [ExpectedRoute]="Vulnerability POAM" and [Status]<>"Closed" and List.Contains({"Critical","High","Medium","Low"},[Severity]) and [#"CVE Source"]="Scanner"),\\n\'\n        \'                    AcasLists = Table.AddColumn(Table.SelectColumns(Active,{"CVE","IP"}),"_Pair",each fxA27KPairs([CVE],[IP]),type list),\\n\'\n        \'                    AcasPairs = Table.Buffer(Table.Distinct(Table.SelectColumns(Table.ExpandListColumn(Table.SelectRows(AcasLists,each not List.IsEmpty([_Pair])),"_Pair"),{"_Pair"}))),\\n\'\n        \'                    Missing = Table.Distinct(Table.SelectColumns(Table.NestedJoin(PairRows,{"_Pair"},AcasPairs,{"_Pair"},"_Miss",JoinKind.LeftAnti),{"_A27KRow"})),\\n\'\n        \'                    AllIds = Table.Distinct(Table.SelectColumns(PairRows,{"_A27KRow"}))\\n\'\n        \'                in Table.SelectColumns(Table.NestedJoin(AllIds,{"_A27KRow"},Missing,{"_A27KRow"},"_Uncovered",JoinKind.LeftAnti),{"_A27KRow"}),\\n\'\n        \'            Covered = Table.Buffer(Covered0),\\n\'\n        \'            RoutedResult = if Table.IsEmpty(Covered) then Buffered else\\n\'\n        \'                let\\n\'\n        \'                    Joined = Table.NestedJoin(Indexed,{"_A27KRow"},Covered,{"_A27KRow"},"_Covered",JoinKind.LeftOuter),\\n\'\n        \'                    Routed = Table.AddColumn(Joined,"_ExpectedRoute",each if Table.IsEmpty([_Covered]) then [ExpectedRoute] else "Source Pivot Only",type text),\\n\'\n        \'                    Reason = Table.AddColumn(Routed,"_RouteReason",each if Table.IsEmpty([_Covered]) then [RouteReason] else if [Status]="Suppressed" then "Covered by ACAS; suppressed in AWS Inspector" else "Covered by ACAS",type text),\\n\'\n        \'                    StatusRoute = Table.AddColumn(Reason,"_RouteStatus",each if Table.IsEmpty([_Covered]) then [RouteStatus] else "Covered by ACAS",type text),\\n\'\n        \'                    Removed = Table.RemoveColumns(StatusRoute,{"_A27KRow","_Covered","ExpectedRoute","RouteReason","RouteStatus"})\\n\'\n        \'                in Table.RenameColumns(Removed,{{"_ExpectedRoute","ExpectedRoute"},{"_RouteReason","RouteReason"},{"_RouteStatus","RouteStatus"}})\\n\'\n        \'        in RoutedResult,\\n\'\n        \'    Output = Table.RemoveColumns(Result,{"_A27KInspectorType","_A27KACAS"},MissingField.Ignore)\\n\'\n        \'in Output\', w)\n    q[\'qry_NormalizedSource\'] = n\n    return q\n'),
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
                raise ValueError(f"{filename}: base hash differs; use exact 4d08f95 base")
            updated = original
            for i, (old, new) in enumerate(anchors, 1):
                if updated.count(old) != 1:
                    raise ValueError(f"{filename}: anchor {i} not present exactly once")
                updated = updated.replace(old, new, 1)
            if digest(updated) != after:
                raise ValueError(f"{filename}: result hash mismatch")
            pending.append((target, updated))
    except (OSError, ValueError) as exc:
        print(f"a27k1 refused: {exc}", file=sys.stderr)
        return 1
    for target, updated in pending:
        target.write_text(updated, encoding="utf-8", newline="\n")
    print("A27K1 applied: all anchors and hashes verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
