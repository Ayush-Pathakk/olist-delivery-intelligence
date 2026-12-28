@echo off
setlocal
cd /d "%~dp0" || goto :fail
set "PY=.venv\Scripts\python.exe"
set "CHECK=import sys,struct; sys.exit(0 if sys.version_info[:2]==(3,11) and struct.calcsize('P')==8 else 1)"

if not exist "%PY%" goto :create
"%PY%" -c "%CHECK%" >nul 2>&1 && goto :install
echo Existing .venv is broken or not Python 3.11. Recreating it.
rmdir /s /q .venv || goto :fail

:create
set "BASE=py -3.11"
%BASE% -c "%CHECK%" >nul 2>&1 && goto :venv
set "BASE=python"
%BASE% -c "%CHECK%" >nul 2>&1 && goto :venv
echo ERROR: 64-bit Python 3.11 was not found.
echo Install it from https://www.python.org/downloads/release/python-3119/
echo Choose "Windows installer (64-bit)", tick "Add python.exe to PATH", then rerun setup.bat.
goto :fail

:venv
%BASE% -m venv .venv || goto :fail

:install
"%PY%" -m pip install --disable-pip-version-check pip==24.3.1 || goto :fail
"%PY%" -m pip install --disable-pip-version-check --only-binary=:all: --require-hashes -r requirements-lock.txt || goto :fail
"%PY%" -m pip check || goto :fail
"%PY%" verify_env.py || goto :fail
"%PY%" -m pytest -q tests || goto :fail
echo.
echo SETUP SUCCEEDED.
if not defined NOPAUSE pause
exit /b 0

:fail
echo.
echo SETUP FAILED. Read the message above and see Troubleshooting in README.md.
if not defined NOPAUSE pause
exit /b 1
