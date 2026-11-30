@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup.cmd first to create windows\.venv.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "..\patch\run_hd_comp0.py" putback --go --firmware-shown 4.04 %*
echo.
pause
