@echo off
setlocal

cd /d "%~dp0"

echo ========================================
echo   Qwen3.5-4B vLLM Server
echo   Runtime: WSL2 / Ubuntu-LLM / vLLM
echo   URL: http://localhost:8000/v1
echo ========================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -Command "wsl.exe -d Ubuntu-LLM -- bash -lc 'cd /mnt/e/AI/program/Qwen3_chat && ./start.sh'"

pause
