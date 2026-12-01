@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo ReGain needs the project Python environment. See the Windows prerequisites in README.md.
  exit /b 2
)
".venv\Scripts\python.exe" -B -m studio.server %*
exit /b %errorlevel%
