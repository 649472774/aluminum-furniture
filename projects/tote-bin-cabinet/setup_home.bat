@echo off
REM Double-click this to set up the project on a fresh Windows PC.
REM Bypasses execution policy for this one script.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_home.ps1"
pause
