# extract_data.ps1
# Step 1 of the training pipeline:
#   Extracts ProductReviewDataset.zip and ProductDATA.zip into ./data/
#   then lists every file ready for ingestion.

$ErrorActionPreference = "Stop"
$DataDir = Join-Path $PSScriptRoot "data"

$Zips = @(
    "ProductReviewDataset.zip",
    "ProductDATA.zip"
)

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  DATA EXTRACTION PIPELINE" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

foreach ($zip in $Zips) {
    $ZipPath = Join-Path $DataDir $zip

    if (-not (Test-Path $ZipPath)) {
        Write-Host "[SKIP] $zip not found at $ZipPath" -ForegroundColor Yellow
        continue
    }

    # Each ZIP extracts into its own sub-folder (name = zip without extension)
    $FolderName = $zip -replace "\.zip$", ""
    $ExtractTo = Join-Path $DataDir $FolderName

    if (Test-Path $ExtractTo) {
        Write-Host "[INFO] Already extracted -> $ExtractTo  (delete folder to re-extract)" -ForegroundColor DarkGray
    } else {
        Write-Host "[EXTRACT] $zip  ->  $ExtractTo ..." -ForegroundColor Green
        Expand-Archive -Path $ZipPath -DestinationPath $ExtractTo -Force
        Write-Host "[OK] Extracted successfully." -ForegroundColor Green
    }

    # List discovered data files
    $Files = Get-ChildItem -Path $ExtractTo -Recurse -File |
             Where-Object { $_.Extension -match "\.(csv|json|jsonl|txt|parquet)$" }

    Write-Host "[FOUND] $($Files.Count) data file(s) in $($zip):" -ForegroundColor Magenta
    foreach ($f in $Files) {
        $SizeMB = [math]::Round($f.Length / 1MB, 2)
        Write-Host "   - $($f.FullName)  ($SizeMB MB)" -ForegroundColor White
    }
    Write-Host ""
}

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  EXTRACTION COMPLETE" -ForegroundColor Cyan
Write-Host "  Next step: run ingest_all.py" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
