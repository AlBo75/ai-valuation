$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
Write-Host "AI Valuation - Windows installer build" -ForegroundColor Cyan

if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw "Python launcher not found. Install Python 3.11+." }
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw "Node.js/npm not found. Install Node.js 20 LTS." }

py -3.11 -m venv .venv
& "$Root\.venv\Scripts\python.exe" -m pip install --upgrade pip
& "$Root\.venv\Scripts\python.exe" -m pip install -r backend\requirements.txt pyinstaller
New-Item -ItemType Directory -Force -Path "$Root\backend\dist" | Out-Null
& "$Root\.venv\Scripts\pyinstaller.exe" --noconfirm --clean --onefile --name backend --distpath "$Root\backend\dist" --workpath "$Root\backend\build" --specpath "$Root\backend" --paths "$Root" --collect-all fastapi --collect-all starlette --collect-all uvicorn --collect-all multipart --collect-all cryptography --collect-all cffi backend\launcher.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }

Set-Location "$Root\frontend"
npm install
if ($LASTEXITCODE -ne 0) { throw "npm install failed." }
npm run dist
if ($LASTEXITCODE -ne 0) { throw "electron-builder failed." }

Write-Host ""
Write-Host "Build complete. Installer is in frontend\release" -ForegroundColor Green
Get-ChildItem "$Root\frontend\release"
