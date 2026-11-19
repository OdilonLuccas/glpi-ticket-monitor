@echo off
setlocal
set "PROJECT_DIR=%~dp0.."
cd /d "%PROJECT_DIR%"
py -3 app.py
if errorlevel 1 pause
