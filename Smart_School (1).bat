@echo off
setlocal enabledelayedexpansion
title Al-Noor Academy - Smart School System

echo.
echo  ============================================================
echo    Al-Noor Academy - Smart School System
echo  ============================================================
echo.

:: ── This .bat must be placed inside the school_managment folder ──
:: ── It auto-detects its own location, so renaming folders is fine ─
set "PROJECT_DIR=%~dp0"
cd /d "%PROJECT_DIR%"

:: ── Check Python is installed ─────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Python is not installed or not on PATH.
    echo  Please install Python 3 from https://www.python.org
    pause
    exit /b 1
)

:: ── Check MySQL is running ────────────────────────────────────
echo  Checking MySQL...
sc query MySQL >nul 2>&1
if errorlevel 1 (
    sc query MySQL80 >nul 2>&1
    if errorlevel 1 (
        echo.
        echo  WARNING: MySQL service may not be running.
        echo  Please start MySQL from XAMPP or MySQL Workbench.
        echo.
        pause
    )
)

:: ── Install requirements (silently) ──────────────────────────
echo  Installing / checking packages...
pip install -r "%PROJECT_DIR%requirements.txt" --quiet
if errorlevel 1 (
    echo.
    echo  ERROR: Failed to install packages.
    echo  Make sure pip is working correctly.
    pause
    exit /b 1
)

:: ── Open browser after 1 second ──────────────────────────────
start "" cmd /c "timeout /t 1 /nobreak >nul && start http://localhost:5000/login"

:: ── Start Flask server ────────────────────────────────────────
echo.
echo  ============================================================
echo    URL      :  http://localhost:5000/login
echo    Username :  admin
echo    Password :  Admin@123
echo.
echo    Browser opens LOGIN page automatically in 1 second...
echo    After login you will be redirected to the Dashboard.
echo    Press Ctrl+C to stop the server.
echo  ============================================================
echo.

python "%PROJECT_DIR%run.py"

echo.
echo  Server stopped. Press any key to close.
pause
endlocal