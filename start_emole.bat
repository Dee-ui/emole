@echo off
rem Start Emole on this computer and open it in the browser. Close this window to stop her.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Emole is not set up yet. Double-click setup_windows.bat first.
  pause
  exit /b 1
)
start "" cmd /c "timeout /t 8 /nobreak >nul & start "" http://127.0.0.1:8000/app"
".venv\Scripts\python.exe" -m web.app
pause
