@echo off
setlocal
cd /d "%~dp0"
python build.py
if errorlevel 1 (
    echo.
    echo [ERROR] La compilacion fallo.
    pause
    exit /b 1
)
echo.
pause
