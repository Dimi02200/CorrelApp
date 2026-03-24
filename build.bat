@echo off
title CorrelApp Builder
echo.
echo  ================================================
echo    CorrelApp — Build Script
echo  ================================================
echo.

:: Check Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Python not found.
    echo  Download it from https://python.org and make sure
    echo  "Add Python to PATH" is checked during install.
    pause
    exit /b 1
)

echo  [1/3] Installing dependencies...
pip install flask flask-cors yfinance numpy pyinstaller --quiet
if errorlevel 1 (
    echo  ERROR: pip install failed. Try running as Administrator.
    pause
    exit /b 1
)

echo  [2/3] Building CorrelApp.exe...
pyinstaller correlapp.spec --noconfirm --clean
if errorlevel 1 (
    echo  ERROR: PyInstaller build failed. See output above.
    pause
    exit /b 1
)

echo  [3/3] Done!
echo.
echo  ================================================
echo    Your app is ready:
echo    dist\CorrelApp.exe
echo.
echo    Double-click it to launch.
echo    No Python needed to run it.
echo  ================================================
echo.

:: Open the dist folder
explorer dist

pause
