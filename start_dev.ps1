# start_dev.ps1
$ErrorActionPreference = "Stop"

$envFile = ".env"
if (Test-Path $envFile) {
    Write-Host "[INIT] Loading environment variables from $envFile..." -ForegroundColor Cyan
    Get-Content $envFile | Where-Object { $_ -match '^[^#]+=' } | ForEach-Object {
        $name, $value = $_.Split('=', 2)
        $name = $name.Trim()
        $value = $value.Trim()
        
        # Remove surrounding quotes if they exist
        if ($value -match "^`"(.*)`"$") { $value = $matches[1] }
        elseif ($value -match "^'(.*)'$") { $value = $matches[1] }
        
        [System.Environment]::SetEnvironmentVariable($name, $value, [System.EnvironmentVariableTarget]::Process)
    }
}
else {
    Write-Host "[WARNING] No .env file found in the root directory!" -ForegroundColor Yellow
}

Write-Host "[INIT] Verifying Required API Keys..." -ForegroundColor Cyan
$groqKey = [System.Environment]::GetEnvironmentVariable("GROQ_API_KEY", [System.EnvironmentVariableTarget]::Process)
$supabaseUrl = [System.Environment]::GetEnvironmentVariable("SUPABASE_URL", [System.EnvironmentVariableTarget]::Process)

if (-not $groqKey -or -not $supabaseUrl) {
    Write-Host "[ERROR] Missing GROQ_API_KEY or SUPABASE_URL in environment/dotenv. Please fix and retry." -ForegroundColor Red
    exit 1
}
else {
    Write-Host "[SUCCESS] Found GROQ and Supabase configuration!" -ForegroundColor Green
}

Write-Host "[START] Launching Backend FastAPI Server..." -ForegroundColor Green
$backendProcess = Start-Process -FilePath "powershell.exe" -ArgumentList "-NoExit -Command `"cd '$PWD'; if (Test-Path venv\Scripts\activate.ps1) { .\venv\Scripts\activate.ps1 }; uvicorn main:app --port 8000`"" -PassThru

Write-Host "[START] Launching Frontend React Server..." -ForegroundColor Green
$frontendProcess = Start-Process -FilePath "powershell.exe" -ArgumentList "-NoExit -Command `"cd '$PWD\frontend'; npm run dev`"" -PassThru

Write-Host "`n============== SERVERS RUNNING ==============" -ForegroundColor Yellow
Write-Host "Backend API  : http://localhost:8000"
Write-Host "Frontend App : http://localhost:5173"
Write-Host "=============================================" -ForegroundColor Yellow
Write-Host "`nPress Ctrl+C in this window to STOP all servers and EXIT." -ForegroundColor Red

try {
    # Keep the script running to allow Ctrl+C trapping
    while ($true) {
        Start-Sleep -Seconds 1
    }
}
finally {
    Write-Host "`n[STOP] Stopping servers..." -ForegroundColor Yellow
    if ($backendProcess) { Stop-Process -Id $backendProcess.Id -Force -ErrorAction SilentlyContinue }
    if ($frontendProcess) { Stop-Process -Id $frontendProcess.Id -Force -ErrorAction SilentlyContinue }
    Write-Host "[DONE] Cleanup complete." -ForegroundColor Green
}
