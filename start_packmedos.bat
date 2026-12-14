@echo off
setlocal
cd /d "%~dp0"

set "VENV_PYTHONW=%USERPROFILE%\.venvs\pmo-scanner\Scripts\pythonw.exe"
set "VENV_PYTHON=%USERPROFILE%\.venvs\pmo-scanner\Scripts\python.exe"

if exist "%VENV_PYTHONW%" (
    start "" "%VENV_PYTHONW%" "%~dp0scanner_adapter\launcher.py"
    exit /b 0
)

if exist "%VENV_PYTHON%" (
    start "" "%VENV_PYTHON%" "%~dp0scanner_adapter\launcher.py"
    exit /b 0
)

where py >nul 2>&1
if %ERRORLEVEL%==0 (
    start "" pyw -3.12 "%~dp0scanner_adapter\launcher.py" 2>nul || start "" py -3.12 "%~dp0scanner_adapter\launcher.py"
    exit /b 0
)

where pythonw >nul 2>&1
if %ERRORLEVEL%==0 (
    start "" pythonw "%~dp0scanner_adapter\launcher.py"
    exit /b 0
)

start "" python "%~dp0scanner_adapter\launcher.py"
endlocal
