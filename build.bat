@echo off
chcp 65001 >nul
echo ========================================
echo UIA Selector Build Tool
echo ========================================
echo.

REM Check if virtual environment exists
if not exist .venv (
    echo Creating virtual environment...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo Error: Failed to create virtual environment
        pause
        exit /b 1
    )
)

echo Activating virtual environment...
call .venv\Scripts\activate.bat

REM Install project dependencies
echo Installing project dependencies...
uv sync --extra dev
if %errorlevel% neq 0 (
    echo Error: Failed to install dependencies
    pause
    exit /b 1
)

REM Check if PyInstaller is installed
python -c "import PyInstaller" 2>nul
if %errorlevel% neq 0 (
    echo Installing PyInstaller...
    pip install pyinstaller
    if %errorlevel% neq 0 (
        echo Error: Failed to install PyInstaller
        pause
        exit /b 1
    )
    echo.
)

echo Starting build process...
echo.

REM Build using spec file
pyinstaller uia-selector.spec --clean

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo Success! Build completed!
    echo ========================================
    echo.
    echo Output location: dist\uia-selector.exe
    echo.
    echo Usage:
    echo   Run directly: uia-selector.exe
    echo.
    echo ========================================
) else (
    echo.
    echo Build failed!
    echo Error code: %errorlevel%
    echo.
)

pause