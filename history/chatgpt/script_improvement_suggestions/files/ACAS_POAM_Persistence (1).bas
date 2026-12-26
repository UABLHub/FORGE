Attribute VB_Name = "ACAS_POAM_Persistence"
Option Explicit
' ============================================================================
' ACAS POA&M - Persistence & operations macros (macro-enabled environments only)
' Gives a no-Python (Excel/Power Query) workbook the SAME persistence the Python
' path has: trend snapshots across runs, manual-note carry-forward by FindingKey,
' Option A colour rules, and one-click refresh. Import as a module (Alt+F11 >
' File > Import File) into the .xlsm, or paste into a new module.
'
' Assumes the v19 tab/table layout:
'   "Trend History"        tblTrendHistory   (RunID..Overall Trend)
'   "Manual Input Tables"  tblVulPOAMManual / tblCompPOAMManual
'                          (FindingKey|AssignedTo|Status|Milestones and Updates|
'                           TargetCompletion|LastModified|ActualCompletionDate|
'                           Admin Comments/Evidence)
'   "Vulnerability POAM" / "Compliance POAM"  with the 21/22-col schema.
' ============================================================================

' ---- (1) Refresh all queries, recalc, stamp a Last Refreshed time -----------
Public Sub Btn_RefreshAndStamp()
    Application.ScreenUpdating = False
    On Error Resume Next
    ThisWorkbook.RefreshAll
    Application.CalculateUntilAsyncQueriesDone
    Application.CalculateFull
    ThisWorkbook.Worksheets("Executive Summary").Range("A2").Value = _
        "Last Refreshed: " & Format(Now, "yyyy-mm-dd hh:mm")
    On Error GoTo 0
    Application.ScreenUpdating = True
    MsgBox "Refresh complete.", vbInformation
End Sub

' ---- (2) Append a per-run snapshot to Trend History (drives trend charts) ----
' Run AFTER a refresh that has loaded the new batch. Pass a RunID (e.g. RUN-2026-07).
Public Sub Btn_AppendTrendSnapshot()
    Dim runId As String
    runId = InputBox("RunID for this snapshot (e.g. RUN-2026-07):", "Append Trend Snapshot", _
                     "RUN-" & Format(Now, "yyyy-mm"))
    If Len(runId) = 0 Then Exit Sub

    Dim vLo As ListObject, cLo As ListObject, tLo As ListObject
    Set vLo = LoOn("Vulnerability POAM")
    Set cLo = LoOn("Compliance POAM")
    Set tLo = LoOn("Trend History")
    If tLo Is Nothing Then MsgBox "Trend History table not found.", vbExclamation: Exit Sub

    Dim vRows As Long, cRows As Long
    vRows = RowCount(vLo): cRows = RowCount(cLo)
    Dim crit As Long, hi As Long, med As Long
    crit = CountVal(vLo, "Severity", "Critical")
    hi = CountVal(vLo, "Severity", "High")
    med = CountVal(vLo, "Severity", "Medium")
    Dim c1 As Long, c2 As Long, c3 As Long
    c1 = CountVal(cLo, "CAT", "CAT I")
    c2 = CountVal(cLo, "CAT", "CAT II")
    c3 = CountVal(cLo, "CAT", "CAT III")
    Dim overdue As Long
    overdue = CountVal(vLo, "SLAStatus", "OVERDUE") + CountVal(cLo, "SLAStatus", "OVERDUE")
    Dim findingRows As Long: findingRows = vRows + cRows

    ' Overall Trend vs the previous snapshot row
    Dim trendTxt As String: trendTxt = "Baseline"
    If tLo.ListRows.Count >= 1 Then
        Dim prevFind As Long, prevOver As Long
        prevFind = CLngSafe(LastVal(tLo, "FindingRows"))
        prevOver = CLngSafe(LastVal(tLo, "OVERDUE"))
        If findingRows < prevFind And overdue <= prevOver Then
            trendTxt = "Improving"
        ElseIf findingRows > prevFind Or overdue > prevOver Then
            trendTxt = "Worsening"
        Else
            trendTxt = "Flat"
        End If
    End If

    With tLo.ListRows.Add
        SetCol tLo, .Index, "RunID", runId
        SetCol tLo, .Index, "Status", "Active"
        SetCol tLo, .Index, "FindingRows", findingRows
        SetCol tLo, .Index, "VulnerabilityRows", vRows
        SetCol tLo, .Index, "CompliancePOAMRows", cRows
        SetCol tLo, .Index, "Critical", crit
        SetCol tLo, .Index, "High", hi
        SetCol tLo, .Index, "Medium", med
        SetCol tLo, .Index, "CAT I", c1
        SetCol tLo, .Index, "CAT II", c2
        SetCol tLo, .Index, "CAT III", c3
        SetCol tLo, .Index, "OVERDUE", overdue
        SetCol tLo, .Index, "Overall Trend", trendTxt
    End With
    MsgBox "Snapshot appended to Trend History (" & runId & ", " & trendTxt & ").", vbInformation
End Sub

' ---- (3) Commit manual entries to history + upsert the carry-forward store ----
Public Sub Btn_CommitManualNotes()
    CommitOneSheet "Vulnerability POAM", "tblVulPOAMManual"
    CommitOneSheet "Compliance POAM", "tblCompPOAMManual"
    MsgBox "Manual notes committed and carried into Manual Input Tables.", vbInformation
End Sub

Private Sub CommitOneSheet(poamSheet As String, manualTable As String)
    Dim lo As ListObject, mlo As ListObject, r As ListRow
    Set lo = LoOn(poamSheet)
    Set mlo = LoByName(manualTable)
    If lo Is Nothing Or mlo Is Nothing Then Exit Sub
    Dim who As String: who = Environ$("USERNAME")
    Dim fk As String, stat As String, asg As String, mile As String, adm As String
    For Each r In lo.ListRows
        fk = CStr(GetCol(lo, r.Index, "FindingKey"))
        If Len(fk) > 0 Then
            stat = CStr(GetCol(lo, r.Index, "Status"))
            asg = CStr(GetCol(lo, r.Index, "Assigned To"))
            mile = CStr(GetCol(lo, r.Index, "Milestones and Updates"))
            adm = CStr(GetCol(lo, r.Index, "Admin Comments/Evidence"))
            ' fold any "New ..." entries into the running text with a date stamp
            Dim newM As String, newA As String
            newM = Trim(CStr(GetCol(lo, r.Index, "New Milestone/Update")))
            newA = Trim(CStr(GetCol(lo, r.Index, "New Admin Comment/Evidence")))
            If Len(newM) > 0 Then mile = AppendStamped(mile, newM, who)
            If Len(newA) > 0 Then adm = AppendStamped(adm, newA, who)
            UpsertManual mlo, fk, asg, stat, mile, adm
            If Len(newM) > 0 Then SetCol lo, r.Index, "New Milestone/Update", ""
            If Len(newA) > 0 Then SetCol lo, r.Index, "New Admin Comment/Evidence", ""
        End If
    Next r
End Sub

Private Sub UpsertManual(mlo As ListObject, fk As String, asg As String, _
                         stat As String, mile As String, adm As String)
    Dim r As ListRow, found As ListRow
    For Each r In mlo.ListRows
        If CStr(GetCol(mlo, r.Index, "FindingKey")) = fk Then Set found = r: Exit For
    Next r
    If found Is Nothing Then Set found = mlo.ListRows.Add
    SetCol mlo, found.Index, "FindingKey", fk
    SetCol mlo, found.Index, "AssignedTo", asg
    SetCol mlo, found.Index, "Status", stat
    SetCol mlo, found.Index, "Milestones and Updates", mile
    SetCol mlo, found.Index, "LastModified", Format(Now, "yyyy-mm-dd hh:mm")
    SetCol mlo, found.Index, "Admin Comments/Evidence", adm
End Sub

Private Function AppendStamped(existing As String, addition As String, who As String) As String
    Dim stamp As String: stamp = "[" & Format(Now, "yyyy-mm-dd") & " " & who & "] "
    If Len(Trim(existing)) = 0 Then
        AppendStamped = stamp & addition
    Else
        AppendStamped = existing & Chr(10) & stamp & addition
    End If
End Function

' ---- (4) Re-apply Option A colour rules to the POA&M sheets ------------------
Public Sub Btn_ApplyFormatting()
    ApplyRules "Vulnerability POAM"
    ApplyRules "Compliance POAM"
    MsgBox "Option A conditional formatting re-applied.", vbInformation
End Sub

Private Sub ApplyRules(sheetName As String)
    Dim lo As ListObject: Set lo = LoOn(sheetName)
    If lo Is Nothing Then Exit Sub
    ColorCol lo, "SLAStatus", Array(Array("OVERDUE", RGB(255, 0, 0), vbWhite), _
        Array("Due Soon", RGB(128, 0, 0), vbWhite), Array("Near Due", RGB(255, 192, 0), vbBlack), _
        Array("On Track", RGB(0, 176, 80), vbWhite), Array("No Due Date", RGB(128, 128, 128), vbWhite))
    ColorCol lo, "Severity", Array(Array("Critical", RGB(128, 0, 0), vbWhite), _
        Array("High", RGB(255, 0, 0), vbWhite), Array("Medium", RGB(255, 192, 0), vbBlack), _
        Array("Low", RGB(0, 176, 80), vbWhite), Array("Info", RGB(128, 128, 128), vbWhite))
    ColorCol lo, "CAT", Array(Array("CAT I", RGB(255, 0, 0), vbWhite), _
        Array("CAT II", RGB(255, 192, 0), vbBlack), Array("CAT III", RGB(0, 176, 80), vbWhite))
    ColorCol lo, "Status", Array(Array("Open", RGB(255, 0, 0), vbWhite), _
        Array("In Progress", RGB(91, 155, 213), vbWhite), Array("Pending Validation", RGB(255, 192, 0), vbBlack), _
        Array("Technical Dependency", RGB(68, 114, 196), vbWhite), Array("Accepted Risk", RGB(112, 48, 160), vbWhite), _
        Array("Closed", RGB(128, 128, 128), vbWhite), Array("Reopened", RGB(192, 0, 0), vbWhite), _
        Array("Needs Review", RGB(237, 125, 49), vbWhite))
End Sub

' ============================ helpers ========================================
Private Function LoOn(sheetName As String) As ListObject
    On Error Resume Next
    Set LoOn = ThisWorkbook.Worksheets(sheetName).ListObjects(1)
    On Error GoTo 0
End Function
Private Function LoByName(tblName As String) As ListObject
    Dim ws As Worksheet, lo As ListObject
    For Each ws In ThisWorkbook.Worksheets
        For Each lo In ws.ListObjects
            If lo.Name = tblName Then Set LoByName = lo: Exit Function
        Next lo
    Next ws
End Function
Private Function ColIdx(lo As ListObject, colName As String) As Long
    On Error Resume Next
    ColIdx = lo.ListColumns(colName).Index
    On Error GoTo 0
End Function
Private Function GetCol(lo As ListObject, rowIdx As Long, colName As String) As Variant
    Dim i As Long: i = ColIdx(lo, colName)
    If i > 0 Then GetCol = lo.ListRows(rowIdx).Range.Cells(1, i).Value Else GetCol = ""
End Function
Private Sub SetCol(lo As ListObject, rowIdx As Long, colName As String, v As Variant)
    Dim i As Long: i = ColIdx(lo, colName)
    If i > 0 Then lo.ListRows(rowIdx).Range.Cells(1, i).Value = v
End Sub
Private Function RowCount(lo As ListObject) As Long
    If lo Is Nothing Then Exit Function
    If Not lo.DataBodyRange Is Nothing Then RowCount = lo.ListRows.Count
End Function
Private Function CountVal(lo As ListObject, colName As String, val As String) As Long
    Dim i As Long, r As ListRow: i = ColIdx(lo, colName)
    If lo Is Nothing Or i = 0 Then Exit Function
    For Each r In lo.ListRows
        If CStr(r.Range.Cells(1, i).Value) = val Then CountVal = CountVal + 1
    Next r
End Function
Private Function LastVal(lo As ListObject, colName As String) As Variant
    Dim i As Long: i = ColIdx(lo, colName)
    If i > 0 And lo.ListRows.Count >= 1 Then LastVal = lo.ListRows(lo.ListRows.Count).Range.Cells(1, i).Value
End Function
Private Function CLngSafe(v As Variant) As Long
    If IsNumeric(v) Then CLngSafe = CLng(v)
End Function
Private Sub ColorCol(lo As ListObject, colName As String, rules As Variant)
    Dim i As Long, rng As Range, k As Long, fc As FormatCondition
    i = ColIdx(lo, colName)
    If i = 0 Then Exit Sub
    Set rng = lo.ListColumns(i).DataBodyRange
    If rng Is Nothing Then Exit Sub
    rng.FormatConditions.Delete
    For k = LBound(rules) To UBound(rules)
        Set fc = rng.FormatConditions.Add(Type:=xlCellValue, Operator:=xlEqual, _
                 Formula1:="=""" & rules(k)(0) & """")
        fc.Interior.Color = rules(k)(1)
        fc.Font.Color = rules(k)(2)
    Next k
End Sub
