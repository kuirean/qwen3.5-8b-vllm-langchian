@echo off
setlocal enabledelayedexpansion
REM ============================================
REM Qwen3.5-4B Web UI Launcher (Windows)
REM ============================================

cd /d "%~dp0"

REM Activate conda env
call conda activate llm_win
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Cannot activate llm_win. Run setup_env.bat first.
    pause
    exit /b 1
)

echo ========================================
echo   Qwen3.5-4B Web UI
echo ========================================
echo.

REM Load .env
if exist .env (
    for /f "usebackq delims== tokens=1,*" %%a in (".env") do (
        set "_key=%%a"
        if not "!_key:~0,1!"=="#" if not "%%a"=="" set "%%a=%%b"
    )
)

REM Check inference server
curl -sf http://localhost:8000/health >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Inference server running: http://localhost:8000
) else (
    echo [WARN] Inference server NOT running!
    echo        Please run start.bat in another terminal first.
    echo.
    pause
    exit /b 1
)

echo.
echo Starting Web UI at http://localhost:7860 ...
echo.

python -m app.main

pause

pause
