@echo off
rem Emole one-click setup for Windows (local mode). Double-click this file.
rem It runs scripts\setup_windows.ps1, which explains every step as it goes.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\setup_windows.ps1"
echo.
pause
