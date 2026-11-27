@echo off
setlocal
cd /d "%~dp0"
echo === AI Valuation diagnostics ===
echo Folder: %CD%
echo.
echo [Node]
where node
node --version
echo.
echo [npm]
where npm
npm --version
echo.
echo [Python launcher]
where py
py -3 --version
echo.
echo [Python]
where python
python --version
echo.
echo [Project files]
if exist ".venv\Scripts\python.exe" (echo Python venv: OK) else (echo Python venv: MISSING)
if exist "frontend\node_modules\electron\dist\electron.exe" (echo Electron: OK) else (echo Electron: MISSING)
if exist "backend\app.py" (echo Backend: OK) else (echo Backend: MISSING)
echo.
pause
