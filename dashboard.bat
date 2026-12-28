@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
  echo ERROR: Environment not found. Run setup.bat first.
  if not defined NOPAUSE pause
  exit /b 1
)
".venv\Scripts\python.exe" -m streamlit run app.py %*
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" echo FAILED with exit code %CODE%. See README.md, Troubleshooting.
if not defined NOPAUSE pause
exit /b %CODE%
