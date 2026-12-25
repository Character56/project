@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title AINCRAD - Arcade Alpha 0.6
if exist ".venv\Scripts\python.exe" goto dependencies
where py >nul 2>nul
if errorlevel 1 goto python_direct
py -3.12 -c "import sys" >nul 2>nul
if not errorlevel 1 (
    py -3.12 -m venv .venv
    if errorlevel 1 goto failure
    goto dependencies
)
py -3 -c "import sys; assert sys.version_info >= (3,10)" >nul 2>nul
if errorlevel 1 goto python_direct
py -3 -m venv .venv
if errorlevel 1 goto failure
goto dependencies
:python_direct
where python >nul 2>nul
if errorlevel 1 goto no_python
python -c "import sys; assert sys.version_info >= (3,10)" >nul 2>nul
if errorlevel 1 goto no_python
python -m venv .venv
if errorlevel 1 goto failure
:dependencies
".venv\Scripts\python.exe" -c "import importlib.metadata as m; assert m.version('arcade') == '3.3.3'" >nul 2>nul
if not errorlevel 1 goto launch
echo Installing Arcade. Internet is required for the first run.
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failure
:launch
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto failure
exit /b 0
:no_python
echo Python 3.10+ is required; Python 3.12 is recommended.
echo https://www.python.org/downloads/
echo Select Add Python to PATH when installing Python.
pause
exit /b 1
:failure
echo The game could not start. Copy the error above and send it for troubleshooting.
pause
exit /b 1
