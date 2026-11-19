@echo off
setlocal
set "PROJECT_DIR=%~dp0.."
cd /d "%PROJECT_DIR%"
py -3 -m pip install --upgrade pip
py -3 -m pip install -r requirements.txt
py -3 -m playwright install chromium
echo.
echo Instalacao concluida. Execute scripts\iniciar_windows.bat
pause
