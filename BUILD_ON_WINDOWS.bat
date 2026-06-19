@echo off
setlocal

echo ============================================================
echo   Lead Verifier - Build Script
echo   This will create LeadVerifier.exe in the dist\ folder.
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python was not found on this computer.
    echo Please install Python 3.12 from https://python.org/downloads
    echo IMPORTANT: During install, check the box "Add python.exe to PATH"
    pause
    exit /b 1
)

echo [1/4] Creating a clean virtual environment...
if exist build_venv rmdir /s /q build_venv
python -m venv build_venv
call build_venv\Scripts\activate.bat

echo.
echo [2/4] Installing dependencies (this can take a few minutes)...
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

echo.
echo [3/4] Building LeadVerifier.exe...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
pyinstaller build.spec --noconfirm

echo.
if exist dist\LeadVerifier.exe (
    echo [4/4] SUCCESS!
    echo.
    echo Your executable is ready at:
    echo   dist\LeadVerifier.exe
    echo.
    echo You can copy that single file anywhere and double-click it to run.
) else (
    echo BUILD FAILED - check the messages above for errors.
)

echo.
pause
