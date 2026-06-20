@echo off
setlocal

cd /d "%~dp0"

echo ========================================
echo   Upgrade WSL vLLM stack to CUDA 12.9
echo ========================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -Command "wsl.exe -d Ubuntu-LLM -- bash -lc 'cd /mnt/e/AI/program/Qwen3_chat && ./upgrade_wsl_vllm_cuda129.sh'"

pause
