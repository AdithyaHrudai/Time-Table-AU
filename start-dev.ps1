# =========================================================
#  TimetableGenius - Local Development Start Script
#  Run this from the app\ directory in PowerShell:
#    .\start-dev.ps1
# =========================================================

$APP_ROOT   = $PSScriptRoot
$BACKEND    = "$APP_ROOT\backend"
$FRONTEND   = "$APP_ROOT\frontend"
$PYTHON = "$APP_ROOT\.venv\Scripts\python.exe"
if (-not (Test-Path $PYTHON)) { throw "Create .venv and install backend/requirements.txt first" }
$env:REACT_APP_BACKEND_URL = "http://localhost:8000"
$env:TIMETABLE_DB = "$BACKEND\timetable.sqlite3"
# -- 2. FastAPI Backend -----------------------------------
Write-Host "[1/2] Backend (FastAPI on :8000)..." -ForegroundColor Yellow
$backendJob = Start-Job -ScriptBlock {
    param($py, $dir)
    & $py -m uvicorn server:app --host 127.0.0.1 --port 8000 --reload --app-dir $dir
} -ArgumentList $PYTHON, $BACKEND
Write-Host "      Backend started (Job ID: $($backendJob.Id))" -ForegroundColor Green

Start-Sleep -Seconds 2

# -- 3. React Frontend ------------------------------------
Write-Host "[2/2] Frontend (React on :3000)..." -ForegroundColor Yellow
$frontendJob = Start-Job -ScriptBlock {
    param($dir)
    Set-Location $dir
    npm start
} -ArgumentList $FRONTEND
Write-Host "      Frontend started (Job ID: $($frontendJob.Id))" -ForegroundColor Green

Write-Host ""
Write-Host "---------------------------------------" -ForegroundColor DarkGray
Write-Host "  Frontend  -> http://localhost:3000"    -ForegroundColor White
Write-Host "  Backend   -> http://localhost:8000"    -ForegroundColor White
Write-Host "  API Docs  -> http://localhost:8000/docs" -ForegroundColor White
Write-Host "---------------------------------------" -ForegroundColor DarkGray
Write-Host ""
Write-Host "Press Ctrl+C to stop watching logs. Jobs keep running." -ForegroundColor DarkGray
Write-Host "To stop all:  Stop-Job $($backendJob.Id), $($frontendJob.Id)" -ForegroundColor DarkGray
Write-Host ""

# Stream job output until user presses Ctrl+C
try {
    while ($true) {
        Receive-Job -Job $backendJob  2>&1 | ForEach-Object { Write-Host "[backend] $_"  -ForegroundColor DarkCyan }
        Receive-Job -Job $frontendJob 2>&1 | ForEach-Object { Write-Host "[frontend] $_" -ForegroundColor DarkMagenta }
        Start-Sleep -Seconds 2
    }
} finally {
    Write-Host "`nDetached from log stream. Jobs still running in background." -ForegroundColor Yellow
}
