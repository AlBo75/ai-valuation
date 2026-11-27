@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "ROOT=%CD%"
set "LOG=%ROOT%\install_log.txt"
echo ================================================ > "%LOG%"
echo AI Valuation - installation log >> "%LOG%"
echo Started: %DATE% %TIME% >> "%LOG%"
echo Project folder: %ROOT% >> "%LOG%"
echo.

where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js not found. Install Node.js 20 LTS from https://nodejs.org/
  echo Node.js not found >> "%LOG%"
  goto fail
)
where npm >nul 2>nul
if errorlevel 1 (
  echo [ERROR] npm not found. Reinstall Node.js and enable "Add to PATH".
  echo npm not found >> "%LOG%"
  goto fail
)
node --version
npm --version

set "PYTHON="
where py >nul 2>nul
if not errorlevel 1 (
  py -3.11 --version >nul 2>nul
  if not errorlevel 1 set "PYTHON=py -3.11"
  if not defined PYTHON (
    py -3 --version >nul 2>nul
    if not errorlevel 1 set "PYTHON=py -3"
  )
)
if not defined PYTHON (
  where python >nul 2>nul
  if not errorlevel 1 (
    python --version
    set "PYTHON=python"
  )
)
if not defined PYTHON (
  echo [ERROR] Python 3.11+ not found. Install from https://www.python.org/downloads/
  echo During installation enable "Add python.exe to PATH".
  echo Python not found >> "%LOG%"
  goto fail
)

echo.
echo [1/3] Creating Python environment...
if not exist ".venv\Scripts\python.exe" (
  %PYTHON% -m venv .venv >> "%LOG%" 2>&1
  if errorlevel 1 (
    echo [ERROR] Could not create Python virtual environment. See install_log.txt
    goto fail
  )
)
".venv\Scripts\python.exe" -m pip install --upgrade pip >> "%LOG%" 2>&1
if errorlevel 1 (
  echo [ERROR] pip update failed. See install_log.txt
  goto fail
)
".venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo [ERROR] Python dependencies installation failed. See install_log.txt
  goto fail
)

echo [2/3] Installing Electron and React dependencies...
pushd "%ROOT%\frontend"
call npm install >> "%LOG%" 2>&1
if errorlevel 1 (
  popd
  echo [ERROR] npm install failed. See install_log.txt
  goto fail
)
popd

echo [3/3] Installation complete.
echo.
echo Installation successful. Now run start.bat
echo Completed successfully >> "%LOG%"
pause
exit /b 0

:fail
echo.
echo Installation failed. Log: "%LOG%"
echo You can send install_log.txt to support for diagnosis.
pause
exit /b 1
