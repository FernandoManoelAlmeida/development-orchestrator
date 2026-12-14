@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "PYTHON_SCRIPT=%SCRIPT_DIR%bootstrap.py"

if not exist "%PYTHON_SCRIPT%" (
    echo Error: bootstrap.py not found in: %SCRIPT_DIR%
    exit /b 1
)

where py >nul 2>&1
if %errorlevel% equ 0 (
    py -3 "%PYTHON_SCRIPT%" %*
) else (
    where python >nul 2>&1
    if %errorlevel% equ 0 (
        python "%PYTHON_SCRIPT%" %*
    ) else (
        echo Error: Python not found. Install Python 3.10 or newer.
        exit /b 1
    )
)
