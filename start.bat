@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "ROOT=%CD%"

if not exist "%ROOT%\.venv\Scripts\python.exe" (
  echo Python environment is missing. Run install.bat first.
  pause
  exit /b 1
)
if not exist "%ROOT%\frontend\node_modules\electron\dist\electron.exe" (
  echo Electron dependencies are missing. Run install.bat first.
  pause
  exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
  echo npm not found. Install Node.js 20 LTS and restart this window.
  pause
  exit /b 1
)

echo Starting local Python API...
start "AI Valuation API" "%ComSpec%" /k ""%ROOT%\.venv\Scripts\python.exe" -m uvicorn backend.app:app --host 127.0.0.1 --port 8765"

echo Waiting for API...
timeout /t 3 /nobreak >nul

echo Starting desktop application...
pushd "%ROOT%\frontend"
call npm run desktop
set "APP_EXIT=%ERRORLEVEL%"
popd

if not "%APP_EXIT%"=="0" (
  echo.
  echo Desktop application stopped with error code %APP_EXIT%.
  echo Check the API window and the terminal output above.
  pause
)
exit /b %APP_EXIT%
