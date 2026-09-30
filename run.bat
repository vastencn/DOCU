@echo off
title DOCU - Modern Documentation File Browser
cd /d "%~dp0"

:: Check if Python is available
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python was not found in your PATH.
    echo Please ensure Python 3.9+ is installed and added to PATH.
    pause
    exit /b 1
)

:: Launch the DOCU desktop application
echo Starting DOCU...
python main.py

:: Pause on non-zero exit code so errors can be inspected
if %errorlevel% neq 0 (
    echo.
    echo [NOTICE] Application exited with error code %errorlevel%.
    pause
)
