@echo off
setlocal

cd /d "%~dp0"

powershell -NoProfile -ExecutionPolicy Bypass -Command "wsl.exe -d Ubuntu-LLM -- bash -lc 'cd /mnt/e/AI/program/Qwen3_chat && ./start.sh'"

pause
