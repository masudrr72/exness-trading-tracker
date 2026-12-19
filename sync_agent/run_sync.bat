@echo off
setlocal
cd /d "%~dp0"

set "NOPAUSE=0"
set "ARGS=%*"
if /i "%~1"=="--no-pause" (
    set "NOPAUSE=1"
    set "ARGS=%2 %3 %4 %5 %6 %7 %8 %9"
)

if not exist ".env" (
    echo [ERROR] .env not found. Copy .env.example to .env and fill it in.
    set "EXITCODE=2"
    goto :finish
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -3 -m venv .venv || python -m venv .venv
)

call ".venv\Scripts\activate.bat"
python -m pip install --quiet --disable-pip-version-check -r ..\requirements.txt
python sync.py %ARGS%
set "EXITCODE=%ERRORLEVEL%"

:finish
if "%NOPAUSE%"=="0" pause
exit /b %EXITCODE%
