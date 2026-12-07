$ErrorActionPreference = 'Stop'
$reportRoot = 'C:\Users\mohan sai praneeth\Desktop\ICS_Project\report'
$reportInput = Join-Path $reportRoot 'output\ICS_Password_Manager_Project_Report.docx'
$reportPdf = Join-Path $reportRoot 'output\ICS_Password_Manager_Project_Report.pdf'
Write-Output 'Connecting to Word'
try { $reportApp = [Runtime.InteropServices.Marshal]::GetActiveObject('Word.Application') } catch { $reportApp = New-Object -ComObject Word.Application }
Write-Output 'Word connection ready'
$reportWasVisible = $reportApp.Visible
$reportAlertsBefore = $reportApp.DisplayAlerts
$reportOpenBefore = $reportApp.Documents.Count
$reportDoc = $null
try {
    if ($reportOpenBefore -eq 0) { $reportApp.Visible = $false }
    $reportApp.DisplayAlerts = 0
    Write-Output 'Opening the report'
    for ($reportExistingIndex = 1; $reportExistingIndex -le $reportApp.Documents.Count; $reportExistingIndex++) {
        if ($reportApp.Documents.Item($reportExistingIndex).FullName -eq $reportInput) { $reportDoc = $reportApp.Documents.Item($reportExistingIndex); break }
    }
    if ($null -eq $reportDoc) { $reportDoc = $reportApp.Documents.Open($reportInput, $false, $false, $false) }
    Write-Output 'Report opened'
    $reportDoc.Repaginate()
    $null = $reportDoc.Fields.Update()
    for ($reportToc = 1; $reportToc -le $reportDoc.TablesOfContents.Count; $reportToc++) {
        $reportDoc.TablesOfContents.Item($reportToc).Update()
    }
    $reportDoc.Repaginate()
    for ($reportToc = 1; $reportToc -le $reportDoc.TablesOfContents.Count; $reportToc++) {
        $reportDoc.TablesOfContents.Item($reportToc).UpdatePageNumbers()
    }
    $null = $reportDoc.Fields.Update()
    $reportDoc.Save()
    Write-Output 'Report saved with updated contents'
    $reportDoc.SaveAs2([string]$reportPdf, 17)
    Write-Output 'PDF exported'
    $reportPages = $reportDoc.ComputeStatistics(2)
    $reportText = @()
    for ($reportIndex = 1; $reportIndex -le $reportPages; $reportIndex++) {
        $reportStart = $reportDoc.GoTo(1, 1, $reportIndex).Start
        if ($reportIndex -lt $reportPages) { $reportEnd = $reportDoc.GoTo(1, 1, ($reportIndex + 1)).Start } else { $reportEnd = $reportDoc.Content.End }
        $reportText += @{page=$reportIndex;text=$reportDoc.Range($reportStart,$reportEnd).Text}
    }
    $reportText | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $reportRoot '.build\page-text.json') -Encoding UTF8
    @{pages=$reportPages;images=$reportDoc.InlineShapes.Count;tables=$reportDoc.Tables.Count;renderer='Microsoft Word native PDF export'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $reportRoot '.build\word-layout.json') -Encoding UTF8
    Write-Output ('Exported ' + $reportPages + ' pages')
}
finally {
    if ($null -ne $reportDoc) { $reportDoc.Close(0) }
    $reportApp.DisplayAlerts = $reportAlertsBefore
    if ($reportApp.Documents.Count -eq 0) { $reportApp.Quit() } else { $reportApp.Visible = $reportWasVisible }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($reportApp)
}
